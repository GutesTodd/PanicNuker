import asyncio
import json
import time
import os

from .service import PanicService

class PanicDaemon:
    def __init__(self, socket_path: str = "/run/panicbutton.sock") -> None:
        self.socket_path: str = socket_path
        self._is_authenticated: bool = False
        self._auth_timestamp: float = 0.0
        self._cached_password: Optional[str] = None
        self.SESSION_TIMEOUT: int = 8 * 3600

    async def run(self) -> None:
        if os.path.exists(self.socket_path):
            os.remove(self.socket_path)
        server = await asyncio.start_unix_server(self._handle_client, path=self.socket_path)
        os.chmod(self.socket_path, 0o666)
        print(f"PanicDaemon started on {self.socket_path} (root mode)")
        async with server:
            await server.serve_forever()

    async def _handle_client(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        data: bytes = await reader.read(4096)
        if not data:
            writer.close()
            await writer.wait_closed()
            return
        try:
            request: dict = json.loads(data.decode('utf-8'))
            command: str = request.get("command", "").upper()
            if command == "AUTH": 
                await self._handle_auth(request, writer)
            elif command == "NUKE":
                await self._handle_nuke(request, writer)
            elif command == "ADD":
                await self._handle_add_path(request, writer)
            elif command == "LIST":
                await self._handle_list_path(request, writer)
            elif command == "REGISTER":
                await self._handle_register(request, writer)
            else:
                writer.write(b"ERROR: Unknown command")

        except json.JSONDecodeError:
            writer.write(b"ERROR: Invalid JSON format")
        except Exception as e:
            writer.write(f"ERROR: {str(e)}".encode())
        finally:
            await writer.drain()
            writer.close()
            await writer.wait_closed()

    def _is_session_valid(self) -> bool:
        if not self._is_authenticated or not self._cached_password:
            return False
        
        elapsed = time.time() - self._auth_timestamp
        if elapsed < self.SESSION_TIMEOUT:
            return True

        self._is_authenticated = False
        self._cached_password = None
        return False

    async def _handle_auth(self, request: dict, writer: asyncio.StreamWriter) -> None:
        password: str | None = request.get("password")
        if not password:
            writer.write(b"ERROR: Password required")
            return
        service = PanicService(password)
        try:
            service.get_all_targets()
            self._is_authenticated = True
            self._auth_timestamp = time.time()
            self._cached_password = password
            writer.write(b"OK: Session opened")
        except Exception:
            writer.write(b"ERROR: Invalid master password")

    async def _handle_nuke(self, request: dict, writer: asyncio.StreamWriter) -> None:
        if not self._is_session_valid() or not self._cached_password:
            writer.write(b"ERROR: Unauthorized. Run 'pb auth' first.")
            return

        options: dict = request.get("options", {})
        secure_wipe: bool = options.get("secure_wipe", False)
        service = PanicService(self._cached_password)
        try:
            result_message: str = await asyncio.to_thread(
                service.execute_nuke, 
                secure_wipe=secure_wipe
            )
        except Exception as e:
            writer.write(f"ERROR during execution: {str(e)}".encode('utf-8'))
        writer.write(result_message.encode('utf-8'))
        
    async def _handle_register(self, request: dict, writer: asyncio.StreamWriter) -> None:
        password = request.get("password")
        self._cached_password = password
        service = PanicService(password)
        if service.create_new_storage(password):
            writer.write(b'{"status": "ok", "message": "OK: Storage created"}')
        else:
            writer.write(b'{"status": "error", "message": "Storage already exists"}')
            
    async def _handle_add_path(self, request: dict, writer: asyncio.StreamWriter) -> None:
        if not self._is_session_valid() or not self._cached_password:
            writer.write(b"ERROR: Unauthorized. Run 'pb auth' first.")
            return
        
        service = PanicService(self._cached_password)
        service.add_target(request.get("path"))
        writer.write(b'{"status": "ok", "message": "OK: Path added in storage"}')
            
    async def _handle_list_path(self, request: dict, writer: asyncio.StreamWriter) -> None:
        if not self._is_session_valid() or not self._cached_password:
            writer.write(b"ERROR: Unauthorized. Run 'pb auth' first.")
            return
        
        service = PanicService(self._cached_password)
        response_dict = {
            "status": "ok",
            "paths": service.get_all_targets()
        }
        response_json = json.dumps(response_dict)
        writer.write(response_json.encode('utf-8'))        
            
            
def main():
    daemon = PanicDaemon()
    try:
        asyncio.run(daemon.run())
    except KeyboardInterrupt:
        pass
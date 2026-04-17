import socket
import json
import typer
from typing import Optional, List
from pathlib import Path
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

PANIC_ART = r"""
╔═════════════════════════════════════════════════════════════════════════════════════╗
║  ██████╗  █████╗ ███╗   ██╗██╗ ██████╗      ###  ..|     ..                         ║
║  ██╔══██╗██╔══██╗████╗  ██║██║██╔════╝      ## |...||#|                             ║
║  ██████╔╝███████║██╔██╗ ██║██║██║            ..||##||. 0 .                          ║
║  ██╔═══╝ ██╔══██║██║╚██╗██║██║██║         #######|..  1  .                          ║
║  ██║     ██║  ██║██║ ╚████║██║╚██████╗   ###|.       1                              ║
║  ╚═╝     ╚═╝  ╚═╝╚═╝  ╚═══╝╚═╝ ╚═════╝               1                              ║
║                                                                                     ║
║                    ██████╗ ██╗   ██╗████████╗████████╗ ██████╗  ##.##.. 0           ║
║                    ██╔══██╗██║   ██║╚══██╔══╝╚══██╔══╝██╔══██╗ ╗###). ;             ║
║                    ██████╔╝██║   ██║   ██║      ██║   ██║  ██║ ║██ #||█             ║
║                    ██╔══██╗██║   ██║   ██║      ██║   ██║  ██║ ║██ ()##             ║
║                    ██████╔╝╚██████╔╝   ██║      ██║   ╚██████╔╝ ╚#.##|..            ║
║                    ╚═════╝  ╚═════╝    ╚═╝      ╚═╝    ╚═════╝     #   1            ║
╚═════════════════════════════════════════════════════════════════════════════════════╝
PanicButton: [bold red]Экстренное. Надежное. Мгновенное.[/bold red] Уничтожение данных.         
"""
console = Console()
app = typer.Typer(rich_markup_mode="rich")
SOCKET_PATH = "/run/panicbutton.sock"

def send_to_daemon(payload: dict) -> dict:
    """Универсальный клиент для общения с root-демоном."""
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
            client.connect(SOCKET_PATH)
            client.sendall(json.dumps(payload).encode('utf-8'))
            response = client.recv(8192).decode('utf-8')
            try:
                return json.loads(response)
            except json.JSONDecodeError:
                return {"status": "raw", "message": response}
                
    except FileNotFoundError:
        return {"status": "error", "message": "Демон не запущен (сокет не найден)"}
    except Exception as e:
        return {"status": "error", "message": str(e)}
    
@app.command()
def init():
    """[bold yellow]Инициализация[/bold yellow]: Установка мастер-пароля (первый запуск)."""
    if Path("/var/lib/panicbutton/storage.enc").exists():
        console.print("[bold red]Ошибка:[/bold red] Система уже инициализирована. Используйте 'pb auth'.")
        return

    password = typer.prompt("Придумайте мастер-пароль", hide_input=True, confirmation_prompt=True)
    
    payload = {
        "command": "REGISTER", 
        "password": password
    }
    
    res = send_to_daemon(payload)
    if "OK" in res.get("message", ""):
        console.print("[bold green]Система успешно инициализирована. Теперь добавьте цели через 'pb add'.[/bold green]")
    else:
        console.print(f"[bold red]Ошибка:[/bold red] {res.get('message')}")

@app.callback(invoke_without_command=True)
def main(ctx: typer.Context):
    """Интро и справка."""
    if ctx.invoked_subcommand is None:
        console.print(f"[bold white]{PANIC_ART}[/bold white]")
        console.print(ctx.get_help())

@app.command()
def auth():
    """Открытие сессии (ввод мастер-пароля)."""
    password = typer.prompt("Введите мастер-пароль", hide_input=True)
    res = send_to_daemon({"command": "AUTH", "password": password})
    
    if "OK" in res.get("message", ""):
        console.print("[bold green]Сессия успешно открыта на 8 часов.[/bold green]")
    else:
        console.print(f"[bold red]Ошибка:[/bold red] {res.get('message')}")

@app.command()
def add(path: str = typer.Argument(..., help="Абсолютный путь к папке")):
    """Добавить новую папку в список целей."""
    password = typer.prompt("Подтвердите мастер-пароль для записи", hide_input=True)
    
    payload = {
        "command": "ADD", 
        "password": password,
        "path": str(Path(path).absolute())
    }
    
    res = send_to_daemon(payload)
    if "OK" in res.get("message", ""):
        console.print(f"[bold green]Путь [cyan]{path}[/cyan] добавлен под защиту.[/bold green]")
    else:
        console.print(f"[bold red]Ошибка:[/bold red] {res.get('message')}")

@app.command(name="list")
def list_targets():
    """Показать все зарегистрированные цели."""
    res = send_to_daemon({"command": "LIST"})
    
    if res.get("status") == "error":
        console.print(f"[bold red]{res.get('message')}[/bold red]")
        return

    paths = res.get("paths", [])
    table = Table(title="Зарегистрированные цели", border_style="cyan")
    table.add_column("№", justify="right", style="dim")
    table.add_column("Абсолютный путь", style="white")

    for i, p in enumerate(paths, 1):
        table.add_row(str(i), p)

    console.print(table)

@app.command()
def nuke(
    secure: bool = typer.Option(False, "--secure", "-s", help="Использовать затирку shred"),
    force: bool = typer.Option(False, "--force", "-f", help="Не запрашивать подтверждение")
):
    """[bold red]АКТИВИРОВАТЬ ПРОТОКОЛ УНИЧТОЖЕНИЯ[/bold red]."""
    if not force:
        confirm = typer.confirm("[bold red]ВНИМАНИЕ![/bold red] Вы собираетесь удалить все цели. Продолжить?", default=False)
        if not confirm:
            raise typer.Abort()

    payload = {
        "command": "NUKE",
        "options": {"secure_wipe": secure}
    }
    
    with console.status("[bold red]Выполнение протокола уничтожения...[/bold red]"):
        res = send_to_daemon(payload)
        
    if "OK" in res.get("message", ""):
        console.print("\n[bold green]Все цели успешно зачищены.[/bold green]")
    else:
        console.print(f"\n[bold red]Провал протокола:[/bold red] {res.get('message')}")

if __name__ == "__main__":
    app()
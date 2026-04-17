import os
import shutil
import sys
from pathlib import Path

def install_service():
    # Находим, где реально лежит бинарник в этой конкретной системе
    bin_path = shutil.which("pb-daemon")
    
    if not bin_path:
        print("Ошибка: Сначала установите пакет через 'uv tool install' или 'pip install'")
        return

    service_content = f"""[Unit]
Description=PanicNuker Infrastructure Daemon
After=network.target

[Service]
Type=simple
User=root
ExecStart={bin_path}
Restart=on-failure

[Install]
WantedBy=multi-user.target
"""
    service_path = Path("/etc/systemd/system/panicnuker.service")
    try:
        service_path.write_text(service_content)
        os.system("systemctl daemon-reload")
        os.system("systemctl enable panicnuker")
        os.system("systemctl start panicnuker")
        
        print(f"Сервис успешно установлен и запущен!")
        print(f"Конфиг: {service_path}")
        print(f"Бинарник: {bin_path}")
    except Exception as e:
        print(f"Критическая ошибка при установке: {e}")
import shutil
import subprocess
from pathlib import Path
from ..domain import TargetDirectoryPath

class FileSystemOperator:
    def __init__(self, secure_wipe: bool) -> None:
        self._secure_wipe = secure_wipe
        
    def remove(self, target: TargetDirectoryPath) -> None:
        if not target.path.exists():
            return
        
        if self._secure_wipe:
            self._shred_directory(target.path)
        
        shutil.rmtree(target.path)
            
    def _shred_directory(self, path: Path) -> None:
        for item in path.rglob("*"):
            if item.is_file():
                try:
                    subprocess.run(
                        ["shred", "-u", "-n", "1", "-z", str(item)],
                        check=True,
                        capture_output=True
                    )
                except subprocess.CalledProcessError:
                    pass
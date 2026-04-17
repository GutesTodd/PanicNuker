from typing import List
from pathlib import Path
from .infrastructure.storage import EncryptedStorage
from .infrastructure.fs import FileSystemOperator
from .domain import TargetDirectoryPath

class PanicService:
    def __init__(self, password: str):
        self.storage = EncryptedStorage(password)
        
    def get_all_targets(self) -> list[str]:
        raw_paths = self.storage.load()
        return [str(Path(p).absolute()) for p in raw_paths]

    def execute_nuke(self, secure_wipe: bool = False) -> str:
        try:
            targets = self.get_all_targets()
            fs = FileSystemOperator(secure_wipe=secure_wipe)
            for target in targets:
                fs.remove(TargetDirectoryPath(path=Path(target)))
            self.storage.save([])
            return f"Успешно удалено объектов: {len(targets)}"
        except Exception as e:
            return f"Ошибка при выполнении: {str(e)}"
        
    def create_new_storage(self, password: str) -> bool:
        if self.storage.exists():
            return False
        self.storage.save([])
        return True
            
    def add_target(self, path_str: str) -> None:
        new_target = TargetDirectoryPath(Path(path_str))
        current_paths = self.storage.load()
        if path_str not in current_paths:
            current_paths.append(str(new_target.path))
            self.storage.save(current_paths)
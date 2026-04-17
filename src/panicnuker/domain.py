from pathlib import Path
from dataclasses import dataclass

class PanicDomainError(Exception):
    pass

class SystemPathViolationError(PanicDomainError):
    pass

@dataclass(frozen=True)
class TargetDirectoryPath:
    path: Path
    
    def __post_init__(self):
        self._validate()
        
    def _validate(self):
        if not self.path.is_absolute():
            raise PanicDomainError(f"Путь '{self.path}' должен быть абсолютным!")
        
        forbidden_exact_paths = {
            Path("/"),
            Path("/home"),
            Path("/root"),
            Path("/boot"),
            Path("/etc"),
            Path("/usr"),
            Path("/bin"),
            Path("/sbin"),
            Path("/var"),
            Path("/dev"),
        }
        
        if self.path in forbidden_exact_paths:
            raise SystemPathViolationError(f"Нельзя указывать системные/корневые пути")
        
        if self.path == Path.home():
            raise SystemPathViolationError(f"Нельзя удалять свою домашнюю папку полностью")
import os
import shutil
from abc import ABC, abstractmethod

class StorageService(ABC):
    @abstractmethod
    def save_file(self, file_path: str, content: bytes) -> str:
        pass

    @abstractmethod
    def get_file_path(self, file_id: str) -> str:
        pass

    @abstractmethod
    def delete_file(self, file_id: str):
        pass

    @abstractmethod
    def exists(self, file_id: str) -> bool:
        pass

class LocalStorageService(StorageService):
    def __init__(self, base_dir: str):
        self.base_dir = base_dir
        os.makedirs(base_dir, exist_ok=True)

    def save_file(self, filename: str, content: bytes) -> str:
        file_path = os.path.join(self.base_dir, filename)
        with open(file_path, "wb") as f:
            f.write(content)
        return file_path

    def get_file_path(self, filename: str) -> str:
        return os.path.join(self.base_dir, filename)

    def delete_file(self, filename: str):
        file_path = self.get_file_path(filename)
        if os.path.exists(file_path):
            os.remove(file_path)

    def exists(self, filename: str) -> bool:
        return os.path.exists(self.get_file_path(filename))

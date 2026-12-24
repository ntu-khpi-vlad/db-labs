import os
import sqlite3
import uuid
from pathlib import Path

from dotenv import load_dotenv

from repository import VehicleRepository
from storage import STORAGE_NAMES, create_storage
from storage.base import StorageError, StoredFileNotFound
from transfer import sha256, upload_file

KINDS = {"1": "фото", "2": "техпаспорт", "3": "страховка"}

MENU = """
=== Автомобілі компанії | сховище: {storage} ===
 1. Список автомобілів        5. Прикріпити файл
 2. Додати автомобіль         6. Файли автомобіля
 3. Змінити автомобіль        7. Скачати файл
 4. Видалити автомобіль       8. Видалити файл
 9. Усі файли у сховищі (посторінково)
10. Перемкнути сховище
 0. Вихід"""


class InputError(Exception):
    pass


def ask_int(prompt: str) -> int:
    try:
        return int(input(prompt))
    except ValueError:
        raise InputError("Потрібне число")


def ask_text(prompt: str, default: str = "") -> str:
    value = input(prompt).strip() or default
    if not value:
        raise InputError("Значення не може бути порожнім")
    return value


class App:
    def __init__(self):
        self.repo = VehicleRepository(Path(os.getenv("DB_PATH") or "data/vehicles.db"))
        self.storage = create_storage(os.getenv("STORAGE") or "filesystem")

    def storage_of(self, file):
        if file["storage"] == self.storage.name:
            return self.storage
        return create_storage(file["storage"])

    def ask_vehicle(self):
        vehicle = self.repo.get(ask_int("ID автомобіля: "))
        if vehicle is None:
            raise InputError("Такого автомобіля немає")
        return vehicle

    def ask_file(self):
        file = self.repo.get_file(ask_int("ID файлу: "))
        if file is None:
            raise InputError("Такого файлу немає")
        return file

    def show_vehicles(self):
        vehicles = self.repo.all()
        if not vehicles:
            print("Список порожній")
        for v in vehicles:
            print(f"{v['id']}. {v['plate']} | {v['model']} | {v['year']} | "
                  f"водій: {v['driver']} | файлів: {len(self.repo.files(v['id']))}")

    def add_vehicle(self):
        vehicle_id = self.repo.create(ask_text("Номер: "), ask_text("Модель: "),
                                      ask_int("Рік: "), ask_text("Водій: "))
        print(f"Додано, ID {vehicle_id}")

    def edit_vehicle(self):
        v = self.ask_vehicle()
        print("Enter залишає старе значення")
        plate = ask_text(f"Номер [{v['plate']}]: ", v["plate"])
        model = ask_text(f"Модель [{v['model']}]: ", v["model"])
        try:
            year = int(ask_text(f"Рік [{v['year']}]: ", str(v["year"])))
        except ValueError:
            raise InputError("Потрібне число")
        driver = ask_text(f"Водій [{v['driver']}]: ", v["driver"])
        self.repo.update(v["id"], plate, model, year, driver)
        print("Змінено")

    def delete_vehicle(self):
        vehicle = self.ask_vehicle()
        for file in self.repo.files(vehicle["id"]):
            self.remove_file(file)
        self.repo.delete(vehicle["id"])
        print("Видалено разом із файлами")

    def attach_file(self):
        vehicle = self.ask_vehicle()
        path = Path(ask_text("Шлях до файлу: ").strip('"'))
        if not path.is_file():
            raise InputError("Файл не знайдено")
        kind = KINDS.get(input("Тип (1 фото, 2 техпаспорт, 3 страховка): ").strip())
        if kind is None:
            raise InputError("Невідомий тип")
        # uuid, щоб файли з однаковою назвою не перезаписувались
        key = f"vehicles/{vehicle['id']}/{uuid.uuid4().hex[:8]}-{path.name}"
        upload_file(self.storage, key, path)
        file_id = self.repo.add_file(vehicle["id"], kind, path.name, self.storage.name,
                                     key, path.stat().st_size, sha256(path))
        print(f"Прикріплено, ID файлу {file_id}, сховище {self.storage.name}")

    def show_files(self):
        files = self.repo.files(self.ask_vehicle()["id"])
        if not files:
            print("Файлів немає")
        for f in files:
            print(f"{f['id']}. {f['kind']} | {f['file_name']} | {f['size']} байт | "
                  f"{f['storage']}: {f['file_key']}")

    def download_file(self):
        file = self.ask_file()
        folder = Path("downloads")
        folder.mkdir(exist_ok=True)
        target = folder / f"{file['id']}-{file['file_name']}"
        self.storage_of(file).download(file["file_key"], target)
        ok = sha256(target) == file["sha256"]
        print(f"Збережено: {target}. Хеш {'збігається' if ok else 'НЕ ЗБІГАЄТЬСЯ'}")

    def remove_file(self, file):
        try:
            self.storage_of(file).delete(file["file_key"])
        except StoredFileNotFound:
            print(f"{file['file_name']}: у сховищі вже немає, прибираю запис")
        self.repo.delete_file(file["id"])

    def delete_file(self):
        self.remove_file(self.ask_file())
        print("Видалено")

    def list_storage(self):
        token, number = None, 1
        while True:
            page = self.storage.list(page_size=5, token=token)
            print(f"--- сторінка {number} ---")
            for item in page.items:
                print(f"{item.key} ({item.size} байт)")
            if page.next_token is None:
                print("Це остання сторінка")
                return
            if input("Enter - далі, q - вийти: ").strip().lower() == "q":
                return
            token, number = page.next_token, number + 1

    def switch_storage(self):
        other = next(n for n in STORAGE_NAMES if n != self.storage.name)
        self.storage = create_storage(other)
        print(f"Нові файли підуть у: {other}")

    def run(self):
        actions = {
            "1": self.show_vehicles, "2": self.add_vehicle, "3": self.edit_vehicle,
            "4": self.delete_vehicle, "5": self.attach_file, "6": self.show_files,
            "7": self.download_file, "8": self.delete_file, "9": self.list_storage,
            "10": self.switch_storage,
        }
        while True:
            print(MENU.format(storage=self.storage.name))
            choice = input("> ").strip()
            if choice == "0":
                return
            if choice not in actions:
                print("Немає такого пункту")
                continue
            try:
                actions[choice]()
            except InputError as e:
                print(e)
            except StoredFileNotFound:
                print("Файлу немає у сховищі (Azure-бакет очищується приблизно через день)")
            except StorageError as e:
                print(f"Помилка сховища: {e}")
            except sqlite3.IntegrityError:
                print("Автомобіль з таким номером уже є")


if __name__ == "__main__":
    load_dotenv()
    try:
        App().run()
    except StorageError as e:
        print(f"Помилка сховища: {e}")
    except (KeyboardInterrupt, EOFError):
        print()

"""Учебная запись на гитару. Запуск в Thonny. Оплата имитируется.
Данные хранятся в памяти до закрытия программы. Скидка 10% — учебный пример.
"""

import hashlib
import hmac
import json
import os
from pathlib import Path


class AuthService:
    """Учебные аккаунты. В файле только соль и хеш пароля, без самого пароля."""
    def __init__(self, path):
        self.path = Path(path)
        self.users = json.loads(self.path.read_text(encoding="utf-8")) if self.path.exists() else {}

    def _save(self):
        temporary = self.path.with_suffix(".tmp")
        temporary.write_text(json.dumps(self.users, ensure_ascii=False, indent=2), encoding="utf-8")
        os.chmod(temporary, 0o600)
        temporary.replace(self.path)

    def _create(self, username, password, role):
        username = username.strip().lower()
        if not username or username in self.users:
            raise ValueError("Логин пустой или уже занят")
        if len(password) < 8:
            raise ValueError("Пароль должен содержать минимум 8 символов")
        salt = os.urandom(16)
        digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 200000)
        self.users[username] = {"role": role, "salt": salt.hex(), "hash": digest.hex()}
        self._save()

    def setup_teacher(self, password):
        if self.users:
            raise ValueError("Первоначальная настройка уже выполнена")
        self._create("teacher", password, "teacher")

    def register_student(self, username, password):
        if "teacher" not in self.users:
            raise ValueError("Сначала владелец должен настроить аккаунт педагога")
        if username.strip().lower() == "teacher":
            raise ValueError("Логин педагога зарезервирован")
        self._create(username, password, "student")

    def login(self, username, password):
        username = username.strip().lower()
        account = self.users.get(username)
        if account:
            digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(account["salt"]), 200000)
            if hmac.compare_digest(digest.hex(), account["hash"]):
                return {"username": username, "role": account["role"]}
        raise ValueError("Неверный логин или пароль")


def read_password(prompt):
    # В Thonny ввод через Shell может быть виден. Это ограничение учебной консоли.
    import sys
    if sys.stdin.isatty():
        from getpass import getpass
        return getpass(prompt)
    return input(prompt)


PRICE = 150000  # Стоимость занятия в копейках: учебный пример 1500 рублей.
DISCOUNT_PERCENT = 10


class Booking:
    def __init__(self, student_id, slot_ids, payment_id, amount):
        self.student_id = student_id
        self.slot_ids = list(slot_ids)
        self.payment_id = payment_id
        self.amount = amount
        self.status = "confirmed"
        self.notes = []
        self.materials = []


class Schedule:
    def __init__(self):
        self.slots = {}  # Время -> free, held или booked.
        self.bookings = []

    def add_slot(self, slot_id):
        if not slot_id.strip() or slot_id in self.slots:
            raise ValueError("Время пустое или уже добавлено")
        self.slots[slot_id] = "free"

    def get_free_slots(self):
        return [slot for slot, status in self.slots.items() if status == "free"]

    def hold_slot(self, slot_id):
        if self.slots.get(slot_id) != "free":
            return False
        self.slots[slot_id] = "held"
        return True

    def release_slot(self, slot_id):
        if self.slots.get(slot_id) == "held":
            self.slots[slot_id] = "free"

    def confirm_slot(self, slot_id, booking):
        if self.slots.get(slot_id) != "held":
            raise ValueError("Окно не удержано")
        self.slots[slot_id] = "booked"
        if booking not in self.bookings:
            self.bookings.append(booking)

    def get_bookings(self):
        return list(self.bookings)


class PaymentService:
    """Имитатор оплаты, не подключён к банку и не списывает деньги."""
    def __init__(self):
        self.counter = 0

    def pay(self, student_id, slot_ids, amount, successful):
        if not successful:
            return {"success": False, "payment_id": None}
        self.counter += 1
        return {"success": True, "payment_id": "DEMO-" + str(self.counter)}


class BookingController:
    def __init__(self, schedule, payment):
        self.schedule = schedule
        self.payment = payment
        self.current_user = None

    def _require_login(self):
        if self.current_user is None:
            raise ValueError("Сначала войдите в аккаунт")

    def _require_teacher(self):
        self._require_login()
        if self.current_user["role"] != "teacher":
            raise ValueError("Доступ разрешён только педагогу")

    def add_slot(self, slot):
        self._require_teacher()
        self.schedule.add_slot(slot)

    def add_slot(self, slot_id):
        self._require_teacher()
        self.schedule.add_slot(slot_id)

    def get_free_slots(self):
        return self.schedule.get_free_slots()

    def get_bookings(self):
        self._require_login()
        bookings = self.schedule.get_bookings()
        if self.current_user["role"] == "teacher":
            return bookings
        return [b for b in bookings if b.student_id == self.current_user["username"]]

    def calculate_price(self, count):
        if count < 1:
            raise ValueError("Нужно выбрать хотя бы одно занятие")
        total = PRICE * count
        if count > 1:
            total = total * (100 - DISCOUNT_PERCENT) // 100
        return total

    def book_lesson(self, student_id, slot_ids, successful):
        self._require_login()
        if self.current_user["role"] != "student" or student_id != self.current_user["username"]:
            raise ValueError("Ученик может записать только себя")
        if not student_id.strip():
            raise ValueError("Укажите имя ученика")
        if not slot_ids or len(set(slot_ids)) != len(slot_ids):
            raise ValueError("Выберите разные временные окна")
        held = []
        for slot in slot_ids:
            if not self.schedule.hold_slot(slot):
                for previous in held:
                    self.schedule.release_slot(previous)
                raise ValueError("Выбранное время уже занято")
            held.append(slot)
        amount = self.calculate_price(len(slot_ids))
        result = self.payment.pay(student_id, slot_ids, amount, successful)
        if not result["success"]:
            for slot in held:
                self.schedule.release_slot(slot)
            return None
        booking = Booking(student_id, slot_ids, result["payment_id"], amount)
        for slot in held:
            self.schedule.confirm_slot(slot, booking)
        return booking

    def add_note(self, booking, text):
        self._require_teacher()
        if not text.strip():
            raise ValueError("Заметка пустая")
        booking.notes.append(text.strip())

    def send_material(self, booking, comment, filename):
        self._require_teacher()
        # В прототипе сохраняется название материала; файл по сети не передаётся.
        if not filename.lower().endswith((".pdf", ".jpeg", ".jpg")):
            raise ValueError("Допустимы только PDF или JPEG")
        booking.materials.append({"comment": comment, "filename": filename})


class BookingView:
    def __init__(self, controller, auth):
        self.controller = controller
        self.auth = auth

    def show_bookings(self, bookings):
        for number, booking in enumerate(bookings, 1):
            print(number, booking.student_id, ", ".join(booking.slot_ids),
                  "Оплачено:", booking.amount / 100, "руб.")
        if not bookings:
            print("Записей пока нет")

    def student_menu(self):
        name = self.controller.current_user["username"]
        action = input("1 — записаться, 2 — посмотреть свои материалы: ")
        if action == "2":
            for booking in self.controller.get_bookings():
                if booking.student_id == name:
                    print("Занятия:", ", ".join(booking.slot_ids))
                    for material in booking.materials:
                        print(material["comment"], "Файл:", material["filename"])
            return
        if action != "1":
            raise ValueError("Нет такого пункта")
        slots = self.controller.get_free_slots()
        if not slots:
            print("Свободного времени нет")
            return
        for number, slot in enumerate(slots, 1):
            print(number, slot)
        numbers = input("Номера окон через запятую: ").split(",")
        indices = [int(number.strip()) - 1 for number in numbers]
        if any(index < 0 or index >= len(slots) for index in indices):
            raise ValueError("Неверный номер окна")
        selected = [slots[index] for index in indices]
        if len(set(selected)) != len(selected):
            raise ValueError("Одно окно нельзя выбрать дважды")
        print("К оплате:", self.controller.calculate_price(len(selected)) / 100, "руб.")
        print("ДЕМО: реального списания денег нет")
        successful = input("Для успешной оплаты введите да: ").strip().lower() == "да"
        booking = self.controller.book_lesson(name, selected, successful)
        print("Запись подтверждена" if booking else "Оплата не прошла, запись не создана")

    def teacher_menu(self):
        self.controller._require_teacher()
        self.controller._require_teacher()
        self.controller._require_teacher()
        action = input("1 — добавить время, 2 — расписание, 3 — заметка ДЗ, 4 — материал: ")
        if action == "1":
            self.controller.add_slot(input("Дата и время занятия: ").strip())
            return
        bookings = self.controller.get_bookings()
        self.show_bookings(bookings)
        if action == "2" or not bookings:
            return
        if action not in ("3", "4"):
            raise ValueError("Нет такого пункта")
        number = int(input("Номер записи: "))
        if not 1 <= number <= len(bookings):
            raise ValueError("Неверный номер записи")
        booking = bookings[number - 1]
        if action == "3":
            self.controller.add_note(booking, input("Заметка о домашнем задании: "))
        else:
            comment = input("Комментарий ученику: ")
            filename = input("Название файла PDF или JPEG: ")
            self.controller.send_material(booking, comment, filename)
        print("Сохранено")

    def run(self):
        print("Учебный прототип записи на гитару")
        print("В Thonny ввод пароля может быть виден в Shell. Используйте учебный пароль.")
        print("Учётные записи сохраняются локально; расписание только на время запуска.")
        while True:
            try:
                if self.controller.current_user is None:
                    action = input("\n1 — вход, 2 — регистрация ученика, 0 — выход: ").strip()
                    if action == "0":
                        return
                    if action not in ("1", "2"):
                        raise ValueError("Выберите 0, 1 или 2")
                    username = input("Логин: ").strip()
                    password = read_password("Пароль: ")
                    if action == "2":
                        self.auth.register_student(username, password)
                        print("Ученик зарегистрирован. Теперь войдите.")
                    else:
                        self.controller.current_user = self.auth.login(username, password)
                        print("Вход выполнен. Роль:", self.controller.current_user["role"])
                else:
                    user = self.controller.current_user
                    print("Аккаунт:", user["username"], "Роль:", user["role"])
                    action = input("1 — действия, 9 — выйти из аккаунта, 0 — закрыть программу: ").strip()
                    if action == "0":
                        return
                    if action == "9":
                        self.controller.current_user = None
                    elif action == "1":
                        if user["role"] == "teacher":
                            self.teacher_menu()
                        else:
                            self.student_menu()
                    else:
                        raise ValueError("Выберите 0, 1 или 9")
            except ValueError as error:
                print("Ошибка:", error)


def main():
    schedule = Schedule()
    for slot in ["01.12.2026 16:00", "01.12.2026 17:00", "03.12.2026 16:00"]:
        schedule.add_slot(slot)
    controller = BookingController(schedule, PaymentService())
    # Thonny может запускать содержимое редактора без переменной __file__.
    script_file = globals().get("__file__")
    if script_file:
        account_path = Path(script_file).resolve().with_name("accounts.local.json")
    else:
        account_dir = Path.home() / ".itmo-guitar"
        account_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
        account_path = account_dir / "accounts.local.json"
    auth = AuthService(account_path)
    if not auth.users:
        print("Первый запуск на компьютере владельца: создайте пароль педагога.")
        print("Логин педагога: teacher. Не используйте пароль от других сервисов.")
        while not auth.users:
            password = read_password("Новый учебный пароль (от 8 символов): ")
            confirmation = read_password("Повторите пароль: ")
            if password != confirmation:
                print("Пароли не совпадают")
                continue
            try:
                auth.setup_teacher(password)
            except ValueError as error:
                print("Ошибка:", error)
    BookingView(controller, auth).run()


if __name__ == "__main__":
    main()

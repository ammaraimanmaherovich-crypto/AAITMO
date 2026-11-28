"""Учебная запись на гитару. Запуск в Thonny. Оплата имитируется.
Данные хранятся в памяти до закрытия программы. Скидка 10% — учебный пример.
"""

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

    def get_free_slots(self):
        return self.schedule.get_free_slots()

    def get_bookings(self):
        return self.schedule.get_bookings()

    def calculate_price(self, count):
        if count < 1:
            raise ValueError("Нужно выбрать хотя бы одно занятие")
        total = PRICE * count
        if count > 1:
            total = total * (100 - DISCOUNT_PERCENT) // 100
        return total

    def book_lesson(self, student_id, slot_ids, successful):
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
        if not text.strip():
            raise ValueError("Заметка пустая")
        booking.notes.append(text.strip())

    def send_material(self, booking, comment, filename):
        # В прототипе сохраняется название материала; файл по сети не передаётся.
        if not filename.lower().endswith((".pdf", ".jpeg", ".jpg")):
            raise ValueError("Допустимы только PDF или JPEG")
        booking.materials.append({"comment": comment, "filename": filename})


class BookingView:
    def __init__(self, controller):
        self.controller = controller

    def show_bookings(self, bookings):
        for number, booking in enumerate(bookings, 1):
            print(number, booking.student_id, ", ".join(booking.slot_ids),
                  "Оплачено:", booking.amount / 100, "руб.")
        if not bookings:
            print("Записей пока нет")

    def student_menu(self):
        name = input("Имя ученика: ").strip()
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
        action = input("1 — добавить время, 2 — расписание, 3 — заметка ДЗ, 4 — материал: ")
        if action == "1":
            self.controller.schedule.add_slot(input("Дата и время занятия: ").strip())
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
        print("Данные только на время запуска. Вход по имени без пароля.")
        while True:
            role = input("\n1 — ученик, 2 — педагог, 0 — выход: ").strip()
            try:
                if role == "0":
                    break
                if role == "1":
                    self.student_menu()
                elif role == "2":
                    self.teacher_menu()
                else:
                    print("Выберите 0, 1 или 2")
            except ValueError as error:
                print("Ошибка:", error)


def main():
    schedule = Schedule()
    for slot in ["01.12.2026 16:00", "01.12.2026 17:00", "03.12.2026 16:00"]:
        schedule.add_slot(slot)
    controller = BookingController(schedule, PaymentService())
    BookingView(controller).run()


if __name__ == "__main__":
    main()

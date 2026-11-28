"""Учебный пример по регламенту преподавателя. Только функции, списки и словари."""
rooms = []
bookings = []


def add_room(name):
    if not isinstance(name, str) or not name.strip():
        raise ValueError("Название комнаты пустое")
    name = name.strip()
    if name in rooms:
        raise ValueError("Комната уже существует")
    rooms.append(name)
    return name


def create_booking(room, start, end):
    if room not in rooms:
        raise ValueError("Комната не найдена")
    if type(start) is not int or type(end) is not int:
        raise ValueError("Часы должны быть целыми числами")
    if not 0 <= start < end <= 24:
        raise ValueError("Укажите часы от 0 до 24, начало раньше конца")
    for booking in bookings:
        if booking["room"] == room and start < booking["end"] and end > booking["start"]:
            raise ValueError("Время пересекается с существующей бронью")
    booking = {"room": room, "start": start, "end": end}
    bookings.append(booking)
    return booking


if __name__ == "__main__":
    add_room("Кабинет гитары")
    print(create_booking("Кабинет гитары", 10, 12))
    print(create_booking("Кабинет гитары", 12, 13))
    for start, end in [(11, 13), (15, 14)]:
        try:
            print(create_booking("Кабинет гитары", start, end))
        except ValueError as error:
            print("Ошибка:", error)

import argparse
import sys
from pathlib import Path

import yaml

# --- Спецификация команд УВМ (Вариант 1) ---
COMMAND_SPECS = {
    'load_const': {
        'opcode': 112,
        'size': 4,
        'fields': [
            ('A', 0, 6),
            ('B', 7, 25),
            ('C', 26, 28),
        ],
    },
    'read_mem': {
        'opcode': 15,
        'size': 2,
        'fields': [
            ('A', 0, 6),
            ('B', 7, 9),
            ('C', 10, 12),
        ],
    },
    'write_mem': {
        'opcode': 20,
        'size': 4,
        'fields': [
            ('A', 0, 6),
            ('B', 7, 9),
            ('C', 10, 25),
            ('D', 26, 28),
        ],
    },
    'bitwise_not': {
        'opcode': 93,
        'size': 4,
        'fields': [
            ('A', 0, 6),
            ('B', 7, 22),
            ('C', 23, 25),
            ('D', 26, 28),
        ],
    },
}

# Соответствие имен операндов в YAML и полей в команде
OPERAND_MAP = {
    'load_const': {'const': 'B', 'addr': 'C'},
    'read_mem': {'src_addr': 'C', 'dst_addr': 'B'},
    'write_mem': {'src_addr': 'D', 'base_addr': 'B', 'offset': 'C'},
    'bitwise_not': {'base_addr': 'C', 'offset': 'B', 'dst_addr': 'D'},
}


def translate_to_internal(program_data: list) -> list:
    """Переводит список команд из YAML во внутреннее представление."""
    internal_repr = []
    for instr in program_data:
        cmd_name = instr.get('cmd')
        if cmd_name not in COMMAND_SPECS:
            raise ValueError(f"Неизвестная команда: {cmd_name}")

        spec = COMMAND_SPECS[cmd_name]
        fields_values = {'A': spec['opcode']}

        for yaml_key, field_name in OPERAND_MAP[cmd_name].items():
            if yaml_key not in instr:
                raise ValueError(f"Отсутствует операнд '{yaml_key}' для команды '{cmd_name}'")
            fields_values[field_name] = instr[yaml_key]

        fields_list = []
        for field_name, _, _ in spec['fields']:
            fields_list.append((field_name, fields_values.get(field_name, 0)))

        internal_repr.append({
            'cmd': cmd_name,
            'fields': fields_list,
            'size': spec['size'],
            'spec': spec,  # Сохраняем спецификацию для этапа сборки
        })
    return internal_repr


def translate_to_machine_code(internal_program: list) -> list:
    """Переводит внутреннее представление в список байтовых строк (по командам)."""
    machine_code = []
    for instr in internal_program:
        cmd_int = 0
        # Собираем 32-битное (или меньше) число из полей
        for field_name, start_bit, end_bit in instr['spec']['fields']:
            # Ищем значение поля
            val = next((v for n, v in instr['fields'] if n == field_name), 0)

            # Проверка, что значение влезает в биты
            max_val = (1 << (end_bit - start_bit + 1)) - 1
            if val > max_val:
                raise ValueError(f"Значение {val} для поля {field_name} не влезает в {end_bit - start_bit + 1} бит")

            # Сдвигаем и применяем побитовое ИЛИ
            cmd_int |= (val << start_bit)

        # Переводим в байты (Little Endian - младший байт вперед)
        # Именно так в тестах: 0x70, 0x91, 0x01, 0x14
        cmd_bytes = cmd_int.to_bytes(instr['size'], byteorder='little')
        machine_code.append(cmd_bytes)
    return machine_code


def main():
    parser = argparse.ArgumentParser(description="Ассемблер для УВМ (Вариант 1)")
    parser.add_argument("source", help="Путь к исходному файлу на языке ассемблера (YAML)")
    parser.add_argument("output", help="Путь к выходному бинарному файлу")
    parser.add_argument("--test", action="store_true", help="Режим тестирования: вывести байты")
    args = parser.parse_args()

    source_path = Path(args.source)
    if not source_path.exists():
        print(f"Ошибка: файл '{source_path}' не найден.", file=sys.stderr)
        sys.exit(1)

    # 1. Чтение YAML-файла
    try:
        with open(source_path, 'r', encoding='utf-8') as f:
            program_data = yaml.safe_load(f)
    except yaml.YAMLError as e:
        print(f"Ошибка при чтении YAML: {e}", file=sys.stderr)
        sys.exit(1)

    # 2. Трансляция в внутреннее представление
    try:
        internal_program = translate_to_internal(program_data)
        # 3. Формирование машинного кода
        machine_code = translate_to_machine_code(internal_program)
    except ValueError as e:
        print(f"Ошибка трансляции: {e}", file=sys.stderr)
        sys.exit(1)

    # 4. Запись в бинарный файл
    with open(args.output, 'wb') as f:
        for cmd_bytes in machine_code:
            f.write(cmd_bytes)

    print(f"Успешно ассемблировано команд: {len(machine_code)}")

    # 5. Вывод в режиме тестирования
    if args.test:
        print("Результат ассемблирования (байты):")
        for i, cmd_bytes in enumerate(machine_code):
            # Красивый вывод: 0x70, 0x91, ...
            hex_str = ", ".join([f"0x{b:02X}" for b in cmd_bytes])
            print(f"Команда {i + 1} ({internal_program[i]['cmd']}): {hex_str}")


if __name__ == "__main__":
    main()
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
    """
    Переводит список команд из YAML во внутреннее представление.
    """
    internal_repr = []
    for instr in program_data:
        cmd_name = instr.get('cmd')
        if cmd_name not in COMMAND_SPECS:
            raise ValueError(f"Неизвестная команда: {cmd_name}")

        spec = COMMAND_SPECS[cmd_name]
        fields_values = {'A': spec['opcode']}

        # Заполняем поля на основе операндов
        for yaml_key, field_name in OPERAND_MAP[cmd_name].items():
            if yaml_key not in instr:
                raise ValueError(f"Отсутствует операнд '{yaml_key}' для команды '{cmd_name}'")
            fields_values[field_name] = instr[yaml_key]

        # Формируем читаемое представление: (Имя_поля, Значение)
        fields_list = []
        for field_name, _, _ in spec['fields']:
            if field_name in fields_values:
                fields_list.append((field_name, fields_values[field_name]))
            else:
                fields_list.append((field_name, 0)) # На случай отсутствия

        internal_repr.append({
            'cmd': cmd_name,
            'fields': fields_list,
            'size': spec['size'],
        })
    return internal_repr


def main():
    parser = argparse.ArgumentParser(description="Ассемблер для УВМ (Вариант 1)")
    parser.add_argument("source", help="Путь к исходному файлу на языке ассемблера (YAML)")
    parser.add_argument("output", help="Путь к выходному бинарному файлу (пока не используется)")
    parser.add_argument("--test", action="store_true", help="Режим тестирования: вывести промежуточное представление")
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

    if not isinstance(program_data, list):
        print("Ошибка: корневой элемент YAML-файла должен быть списком команд.", file=sys.stderr)
        sys.exit(1)

    # 2. Трансляция в внутреннее представление
    try:
        internal_program = translate_to_internal(program_data)
    except ValueError as e:
        print(f"Ошибка трансляции: {e}", file=sys.stderr)
        sys.exit(1)

    # 3. Вывод в режиме тестирования
    if args.test:
        print("Внутреннее представление программы:")
        for i, instr in enumerate(internal_program):
            fields_str = ", ".join([f"({name}, {value})" for name, value in instr['fields']])
            print(f"Команда {i+1}: {instr['cmd']} -> [{fields_str}] (размер: {instr['size']} байт)")
    else:
        print(f"Программа успешно прочитана и транслирована. Команд: {len(internal_program)}")


if __name__ == "__main__":
    main()
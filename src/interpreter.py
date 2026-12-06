import argparse
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

# --- Параметры виртуальной машины ---
MEMORY_SIZE = 65536  # Размер памяти 64 КБ
PROGRAM_START = 1024  # С какого адреса загружается программа

# Спецификация команд (для декодирования)
COMMAND_SPECS = {
    112: {'name': 'load_const', 'size': 4, 'fields': {'A': (0, 6), 'B': (7, 25), 'C': (26, 28)}},
    15: {'name': 'read_mem', 'size': 2, 'fields': {'A': (0, 6), 'B': (7, 9), 'C': (10, 12)}},
    20: {'name': 'write_mem', 'size': 4, 'fields': {'A': (0, 6), 'B': (7, 9), 'C': (10, 25), 'D': (26, 28)}},
    93: {'name': 'bitwise_not', 'size': 4, 'fields': {'A': (0, 6), 'B': (7, 22), 'C': (23, 25), 'D': (26, 28)}},
}


def decode_instruction(memory, ip):
    """Читает байты из памяти и декодирует их в команду."""
    first_byte = memory[ip]
    opcode = first_byte & 0x7F

    if opcode not in COMMAND_SPECS:
        raise ValueError(f"Неизвестный опкод {opcode} по адресу {ip}")

    spec = COMMAND_SPECS[opcode]
    size = spec['size']

    cmd_bytes = memory[ip:ip + size]
    cmd_int = int.from_bytes(cmd_bytes, byteorder='little')

    fields = {}
    for field_name, (start, end) in spec['fields'].items():
        mask = (1 << (end - start + 1)) - 1
        fields[field_name] = (cmd_int >> start) & mask

    return spec['name'], fields, size


def execute_instruction(cmd_name, fields, memory):
    """Выполняет одну команду, изменяя память."""
    if cmd_name == 'load_const':
        b_val = fields['B']
        c_addr = fields['C']
        memory[c_addr] = b_val

    elif cmd_name == 'read_mem':
        c_addr = fields['C']
        b_addr = fields['B']
        src_mem_addr = memory[c_addr]
        memory[b_addr] = memory[src_mem_addr]

    elif cmd_name == 'write_mem':
        d_addr = fields['D']
        b_addr = fields['B']
        c_offset = fields['C']

        value = memory[d_addr]
        target_addr = memory[b_addr] + c_offset
        memory[target_addr] = value

    elif cmd_name == 'bitwise_not':
        pass


def dump_memory_to_xml(memory, start_addr, end_addr, output_path):
    """Сохраняет диапазон памяти в XML-файл."""
    root = ET.Element("memory")
    for addr in range(start_addr, end_addr + 1):
        if addr < len(memory):
            cell = ET.SubElement(root, "cell", address=str(addr))
            cell.set("value", str(memory[addr]))

    tree = ET.ElementTree(root)
    ET.indent(tree, space="  ")
    tree.write(output_path, encoding="utf-8", xml_declaration=True)


def main():
    parser = argparse.ArgumentParser(description="Интерпретатор УВМ")
    parser.add_argument("input_bin", help="Путь к бинарному файлу программы")
    parser.add_argument("output_xml", help="Путь к XML-файлу для дампа памяти")
    parser.add_argument("range_str", help="Диапазон адресов для дампа (например, 100-120)")
    args = parser.parse_args()

    # Инициализация памяти обычным списком (может хранить любые числа)
    memory = [0] * MEMORY_SIZE

    try:
        with open(args.input_bin, 'rb') as f:
            program_data = f.read()
    except FileNotFoundError:
        print(f"Ошибка: файл '{args.input_bin}' не найден.", file=sys.stderr)
        sys.exit(1)

    # Загружаем программу в память
    for i, byte_val in enumerate(program_data):
        memory[PROGRAM_START + i] = byte_val

    ip = PROGRAM_START
    program_size = len(program_data)

    print(f"Начало выполнения программы по адресу {PROGRAM_START}...")

    while ip < PROGRAM_START + program_size:
        try:
            cmd_name, fields, size = decode_instruction(memory, ip)
            execute_instruction(cmd_name, fields, memory)
            ip += size
        except Exception as e:
            print(f"Ошибка выполнения по адресу {ip}: {e}", file=sys.stderr)
            break

    print("Программа успешно выполнена.")

    try:
        start_str, end_str = args.range_str.split('-')
        start_addr, end_addr = int(start_str), int(end_str)
        dump_memory_to_xml(memory, start_addr, end_addr, args.output_xml)
        print(f"Дамп памяти сохранен в {args.output_xml} (адреса {start_addr}-{end_addr})")
    except ValueError:
        print("Ошибка: неверный формат диапазона. Используйте 'начало-конец', например '100-110'.", file=sys.stderr)


if __name__ == "__main__":
    main()
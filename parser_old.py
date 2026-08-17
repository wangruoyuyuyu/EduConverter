import re

TEXTSIGNS = [bytes.fromhex("00000000000000000000000000000000")]
LINESEP = b"\x01\x00\x32\x00\x96"


def parse_ee_bin(bin_: bytes):
    if not bin_.startswith(b"\x00WSTUDIO"):
        return "nonfile"
    e = None
    # print([i.end() for i in re.finditer(TEXTSIGNS[0], bin_)])
    for i in TEXTSIGNS:
        try:
            end = list(re.finditer(i, bin_))[-1].end()
        except AttributeError:
            continue
        if end:
            e = end + 37
            break
    text = bin_[e:]
    return decode_utf16_until_error(text[:-86])[0]


def decode_utf16_until_error(binary_data: bytes, start_index: int = 0):
    """
    用UTF-16 Little Endian解析二进制，直到无法解析
    :param binary_data: 待解析的二进制数据（bytes类型，如十六进制转来的bytes）
    :param start_index: 起始解析位置（默认从0开始，可指定文本段起点）
    :return: 可解析的文本、解析终止的索引（便于后续处理剩余数据）
    """
    # print(binary_data)
    lineseps = get_line_seps(binary_data)
    linedict = dict(zip(lineseps[0], lineseps[1]))
    # print(linedict)
    parsed_text = []  # 存储解析成功的文本
    current_index = start_index  # 当前解析位置
    data_length = len(binary_data)  # 二进制数据总长度

    while current_index <= data_length - 2:  # 确保剩余至少2字节（UTF-16基本单位）
        # 每次读取2字节（UTF-16 Little Endian的1个字符）
        two_bytes = binary_data[current_index : current_index + 2]
        if current_index in lineseps[0]:
            current_index = linedict[current_index]
            parsed_text.append("\n")  # 换行
            # print(current_index <= data_length - 2, current_index, data_length - 2)
            continue  # 跳过换行元数据
        elif current_index + 1 in lineseps[0]:
            try:
                # 尝试解码：指定utf-16-le（因你的数据有FF FE BOM，对应Little Endian）
                char = two_bytes.decode("utf-16-le")
                # 过滤不可打印字符（可选，如格式控制符，保留可阅读文本）
                if char.isprintable() or char in ("\n", "\t", " "):
                    parsed_text.append(char)
            except UnicodeDecodeError:
                pass
            current_index = linedict[current_index + 1]
            parsed_text.append("\n")
            # print(current_index <= data_length - 2, current_index, data_length)
            continue

        try:
            # 尝试解码：指定utf-16-le（因你的数据有FF FE BOM，对应Little Endian）
            char = two_bytes.decode("utf-16-le")
            # 过滤不可打印字符（可选，如格式控制符，保留可阅读文本）
            if char.isprintable() or char in ("\n", "\t", " "):
                parsed_text.append(char)
            # 移动到下一个2字节
            current_index += 2
        except UnicodeDecodeError:
            # 解码失败：终止解析，返回已解析内容和当前位置
            print(f"在索引{current_index}处解码失败，停止解析")
            break

    # 处理剩余1字节（不足2字节，无法解码，直接终止）
    if current_index == data_length - 1:
        print(f"剩余1字节（索引{current_index}），无法解析，停止解析")

    # 返回拼接的文本和终止索引
    return "".join(parsed_text), current_index


def get_line_seps(binary_data: bytes):
    starts, ends = list(), list()
    for i in re.finditer(LINESEP, binary_data):
        ends.append(i.end() + 12)
        starts.append(i.start() - 5)
    return starts, ends


if __name__ == "__main__":
    import tkinter.filedialog

    with open(tkinter.filedialog.askopenfilename(), "rb+") as f:
        print(parse_ee_bin(f.read()))

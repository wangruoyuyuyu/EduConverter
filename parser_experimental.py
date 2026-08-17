import re

def hex_to_bytes(hex_str):
    """将十六进制字符串转换为二进制字节流"""
    # 移除所有空格并转换为字节
    clean_hex = re.sub(r'\s+', '', hex_str)
    return bytes.fromhex(clean_hex)

def extract_utf16_text_blocks(raw_bytes):
    """提取二进制流中所有UTF-16编码的可见文本块（小端序）"""
    text_blocks = []
    n = len(raw_bytes)
    i = 0

    while i < n:
        # 情况1：遇到UTF-16 BOM（FF FE）
        if i + 1 < n and raw_bytes[i] == 0xFF and raw_bytes[i+1] == 0xFE:
            bom_pos = i
            i += 2  # 跳过BOM
            text_start = i
            
            # 持续解析可见字符
            while i + 1 < n:
                # 小端序转Unicode码点
                char_code = (raw_bytes[i+1] << 8) | raw_bytes[i]
                # 判断是否为可见字符（包含英文、中文、数字和常见符号）
                if (0x20 <= char_code <= 0x7E) or  (0x4E00 <= char_code <= 0x9FFF) or  (0x3040 <= char_code <= 0x30FF) or  (0xAC00 <= char_code <= 0xD7AF):    
                    i += 2
                else:
                    break
            
            # 提取有效文本块
            if i > text_start:
                text_bytes = raw_bytes[bom_pos:i]
                try:
                    text = text_bytes.decode("utf-16-le")
                    text_blocks.append({
                        "text": text,
                        "start": bom_pos,
                        "end": i - 1
                    })
                except UnicodeDecodeError:
                    pass  # 解码失败则跳过
        
        # 情况2：无BOM但可能是UTF-16文本
        elif i + 1 < n:
            char_code = (raw_bytes[i+1] << 8) | raw_bytes[i]
            if (0x20 <= char_code <= 0x7E) or (0x4E00 <= char_code <= 0x9FFF):
                text_start = i
                i += 2
                
                # 继续解析后续字符
                while i + 1 < n:
                    next_char = (raw_bytes[i+1] << 8) | raw_bytes[i]
                    if (0x20 <= next_char <= 0x7E) or (0x4E00 <= next_char <= 0x9FFF):
                        i += 2
                    else:
                        break
                
                # 提取文本块
                text_bytes = raw_bytes[text_start:i]
                try:
                    text = text_bytes.decode("utf-16-le")
                    text_blocks.append({
                        "text": text,
                        "start": text_start,
                        "end": i - 1
                    })
                except UnicodeDecodeError:
                    pass  # 解码失败则跳过
        else:
            i += 1
    
    return text_blocks

def filter_user_input_text(all_text_blocks):
    """过滤编辑器自带的功能文本，保留用户输入文本"""
    # 编辑器功能文本关键词列表（可根据实际情况扩展）
    editor_keywords = [
        "FS Math Type", "MS Extra", "SinSun", "Microsoft YaHei",
        "Auto", "Math", "Type", "Extra", "Microsoft", "YaHei"
    ]
    
    user_texts = []
    for block in all_text_blocks:
        text = block["text"].strip()
        # 过滤条件：不含编辑器关键词且长度合理
        if (not any(keyword in text for keyword in editor_keywords)) and len(text) >= 1:
            user_texts.append(block)
    
    return user_texts

def mark_format_data_ranges(raw_length, user_texts):
    """标记格式数据的位置范围"""
    format_ranges = []
    prev_end = -1
    
    # 处理用户文本前的格式数据
    if user_texts:
        first_start = user_texts[0]["start"]
        if first_start > 0:
            format_ranges.append({
                "type": "格式数据",
                "start": 0,
                "end": first_start - 1,
                "length": first_start
            })
        
        # 处理用户文本之间的格式数据
        for i in range(1, len(user_texts)):
            prev_end_pos = user_texts[i-1]["end"]
            curr_start_pos = user_texts[i]["start"]
            if curr_start_pos > prev_end_pos + 1:
                format_ranges.append({
                    "type": "格式数据",
                    "start": prev_end_pos + 1,
                    "end": curr_start_pos - 1,
                    "length": curr_start_pos - prev_end_pos - 1
                })
        
        # 处理用户文本后的格式数据
        last_end = user_texts[-1]["end"]
        if last_end < raw_length - 1:
            format_ranges.append({
                "type": "格式数据",
                "start": last_end + 1,
                "end": raw_length - 1,
                "length": raw_length - last_end - 1
            })
    else:
        # 没有用户文本时，全部视为格式数据
        format_ranges.append({
            "type": "格式数据",
            "start": 0,
            "end": raw_length - 1,
            "length": raw_length
        })
    
    return format_ranges

def print_hex_chunk(data, start, end, max_chars=32):
    """打印指定范围内的十六进制片段（用于预览格式数据）"""
    chunk = data[start:end+1]
    hex_str = chunk.hex().upper()
    # 每两个字符加一个空格（十六进制可读性处理）
    formatted = ' '.join([hex_str[i:i+2] for i in range(0, len(hex_str), 2)])
    # 限制显示长度，过长则省略
    if len(formatted) > max_chars:
        return formatted[:max_chars] + "..."
    return formatted

def main():
    # ==============================
    # 替换为你的原始十六进制数据
    # ==============================
    raw_hex_data = """
    005753545544494F350700020001000000000000FFFEFF00FFFEFF00FFFEFF00FFFEFF00FFFEFF00FFFEFF00FFFEFF00FFFEFF000000000000000000190C4600530020004D00610074006800200054007900700065000000028B5B534F00000C4600530020004D006100740068002000540079007000650000000C4600530020004D006100740068002000540079007000650002000C4600530020004D006100740068002000540079007000650002000C4600530020004D006100740068002000540079007000650000000850004D0020004500780074007200610000000C4600530020004D006100740068002000540079007000650000000C4600530020004D006100740068002000540079007000650001000C4600530020004D006100740068002000540079007000650000000C4600530020004D00610074006800200054007900700065000200C80082003C003C003C0050002800C80064003200B40078004100410041005A003C006400654400001400000000000000000000000000060000007A00F401000000000000000000FC3300F3FC3300F30C000300A1000200FFFEFF028B5B534FFFFEFF06530069006D00530075006E000300FFFEFF04AE5F6F8FC596D19EFFFEFF0F4D006900630072006F0073006F00660074002000590061004800650069003200FFFEFF0C4600530020004D0061007400680020005400790070006500FFFEFF000B0000000008020032000100200802000807000000003200020020080200DC050000000032000300200802007805000000003200040020080200B0040000000032000500020802000100010032000600020802000000010032000700041802000000C0FF32000000C0FF080004180200C07000FF3200C07000FF09000004320002000A00000003000B0000043200030001000000000000000000000000FFFFFFFFFFFFECEEFF7D491FFFBD814FFF4D50C0FF59BB9BFFA26480FFC6AC4BFF4696F7FFFF0000FF800080FF01000000000000000500040000000001000138FF020008ECFF0300016AFF0400021AFE0100000000000001000000000030000000C8000100000000000000070006000000040201004305000400FFFEFF010130020046000002FFFEFF012E000300620000FFFEFF018B4FFFFEFF012E000400420400FFFEFF01013005002F07001F00DC9600FFFEFF041030547B4868113006002F08001F00DC9600FFFEFF041030E389906711300B000B0001000300040000E400010002000101080000E40003000102040000E40004000103040000E40005000104040000E40006000B05040000E4000200010007000B08040100E6000300020008000309040000E50004000900030A040000E50004000A000B08040200E400010003000B000B08040300E4000100040001000000000000000001000000000080202048010010D0010010270000882C000010270000882C0000B004B00401002020FFFF100001000000000000000000000000000010000000000000000000000000000000000000000000000000000000000000000000000000000000000070170000000301FF0000000100000001002020FFFF1000010000000000000000000000000000100000000000000000000000000000000000000000000000000000000000000000002700000032003200FFFEFF04B70023006E00B7000B0001000000320096000000800400000200010032009600000081082000030002003200960000008204200004000300320096000000830420000500040032009600000084042000060006003200960000008504200207000000320096000000880441020800000032009600000089044000090000003200960000008A0440000A000000320096000000880462020B000000320096000000880483020601010005000080FFFF000000000000044100750074006F0001000300050000000D000000010001000C0000000100000000000000000000001003010000000800000000000200000000000000000000000009200080FFFEFF000080FFFF000000000000044100750074006F0001000300050000000D000000010001000C000000010000000000000000000000100A03000000080000000000020000000000000000000000000A200080FFFEFF000080FFFF000000000000044100750074006F0001000300050000000F000000010001000E0000000100000000000000000000000003010000000800000000000400000000000000000000000010800080FFFEFF000080FFFF000000000000044100750074006F0001000300050000001C000000010001001B0000000100000000000000000000000019054000000800000000000400000000000000000000000030800080FFFEFF000080FFFF000000000000044100750074006F0001000300050000000D000000010001000C0000000100000000000000000000001003010000000800000000000200000000000000000000000000000080FFFEFF000500092006000A20000014144311050A0A0A1E00201C00000000000000000000000000000000FFFFFF0000FF01FF000001FF000054004600FFFEFF0220002800FFFEFF0229002000FFFEFF00FFFEFF012E00FFFEFF00FFFEFF00C8009600FFFF007F00000000010001201C00000000190000000000000000000000000000000000002020FFFF1000010000000000000000000000000000100000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000800301000000010001000000010000000B001C00000074006500730074003100200074006500730074003200200074006500730074003300200074006500730074003400740065007300740035000600090006000A0006000B0005000A0005000B000100320096000000000000FFFF01000000000000010001000000B80B00000000000000900100009001000000FA000000000000140024000900000034089A0B3200320096009600C800C8002700000032003200FFFEFF04B70023006E00B70099080000FFFFFFFF
    """
    
    # 处理数据
    raw_bytes = hex_to_bytes(raw_hex_data)
    all_text_blocks = extract_utf16_text_blocks(raw_bytes)
    user_texts = filter_user_input_text(all_text_blocks)
    format_ranges = mark_format_data_ranges(len(raw_bytes), user_texts)
    
    # 输出结果
    print("="*70)
    print("EduEditer数据解析结果")
    print("="*70)
    
    # 显示用户输入文本
    print("\n【用户输入文本】")
    if user_texts:
        for i, text_info in enumerate(user_texts, 1):
            print(f"文本块 {i}:")
            print(f"  内容: {text_info['text']}")
            print(f"  字符数: {len(text_info['text'])}")
            print(f"  在原始数据中的位置: 字节 {text_info['start']} - {text_info['end']}")
            print(f"  占用字节数: {text_info['end'] - text_info['start'] + 1}")
            print("-"*50)
    else:
        print("  未检测到用户输入文本")
    
    # 显示格式数据
    print("\n【编辑器格式数据】")
    if format_ranges:
        for i, range_info in enumerate(format_ranges, 1):
            print(f"格式块 {i}:")
            print(f"  位置: 字节 {range_info['start']} - {range_info['end']}")
            print(f"  长度: {range_info['length']} 字节")
            print(f"  数据片段: {print_hex_chunk(raw_bytes, range_info['start'], range_info['end'])}")
            print("-"*50)
    else:
        print("  未检测到格式数据")

if __name__ == "__main__":
    main()

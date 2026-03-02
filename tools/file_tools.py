# file_tools.py 文件操作工具
import re


def extract_code_from_tags(content):
    """
    从内容中提取自定义标签内的代码
    """
    # 查找 <GENERATED_CODE filename="...">...</GENERATED_CODE> 格式的标签
    pattern = r'<GENERATED_CODE\s+filename="[^"]*">([\s\S]*?)</GENERATED_CODE>'
    matches = re.findall(pattern, content)

    if matches:
        # 如果找到标签，只返回标签内的内容
        # 如果有多个匹配，返回第一个
        return matches[0].strip()

    # 如果没有找到标签，返回原始内容
    return content


class FileTools:
    """
    文件操作工具类
    """
    @staticmethod
    def write_file_with_code_extraction(filename, content):
        """
        写入文件，但会先尝试从自定义标签中提取代码
        """
        # 提取代码内容
        actual_content = extract_code_from_tags(content)

        # 写入文件
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(actual_content)

        return f"成功写入文件: {filename}"
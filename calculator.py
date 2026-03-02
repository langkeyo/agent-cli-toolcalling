#!/usr/bin/env python
# -*- coding: utf-8 -*-
import sys

def main():
    while True:
        try:
            user_input = input("请输入数字和操作符，如 5 + 3：")
            num1, operator, num2 = user_input.split(' ')
            num1, num2 = int(num1), int(num2)
            if operator == '+':
                print(num1 + num2)
elif operator == '-':
    print(num1 - num2)  # 缺少缩进，这是语法错误
elif operator == '*':
    print(num1 * num2)  # 缺少缩进
elif operator == '/':
    print(num1 / num2)  # 缺少缩进
        except ValueError:
            print("无效的输入，请重试。")
        except ZeroDivisionError:
            print("不能除以零，请重试。")
        except Exception as e:
            print(f"发生错误：{e}", file=sys.stderr)

if __name__ == '__main__':
    main()
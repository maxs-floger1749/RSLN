"""Conservative voice calculator for the assistant."""
import logging
import math


class Calculator:
    def __init__(self):
        self.operations_map = {
            "слож": "+", "+": "+",
            "выче": "-", "-": "-",
            "умнож": "*", "x": "*", "*": "*",
            "дел": "/", "/": "/",
            "степен": "**", "^": "**", "**": "**",
        }

    def _get_operation(self, tokens):
        for token in tokens:
            for keyword, operation in self.operations_map.items():
                if token.lower().startswith(keyword):
                    return operation
        return None

    def _perform_operation(self, op, num1, num2):
        if op == "+":
            result = num1 + num2
        elif op == "-":
            result = num1 - num2
        elif op == "*":
            result = num1 * num2
        elif op == "/":
            if num2 == 0:
                raise ValueError("Деление на ноль невозможно.")
            result = num1 / num2
        elif op == "**":
            if abs(num2) > 1000:
                raise ValueError("Показатель степени слишком велик (максимум 1000).")
            result = num1 ** num2
        else:
            raise ValueError("Неизвестная операция.")
        if isinstance(result, complex) or not math.isfinite(result):
            raise ValueError("Результат не является конечным вещественным числом.")
        return result

    def calculate(self, voice):
        try:
            tokens = str(voice).replace(",", ".").split()
            if len(tokens) < 3:
                return "Недостаточно данных для выполнения операции."
            num1 = float(tokens[-2])
            num2 = float(tokens[-1])
            if not math.isfinite(num1) or not math.isfinite(num2):
                return "Используйте конечные числа."
            operation = self._get_operation([tokens[0], tokens[-3]])
            if operation is None:
                return "Неизвестная операция. Попробуйте ещё раз."
            result = self._perform_operation(operation, num1, num2)
            return f"{num1:g} {operation} {num2:g} = {result:g}"
        except (ValueError, OverflowError, ZeroDivisionError) as exc:
            logging.warning("Ошибка вычисления для ввода %r: %s", voice, exc)
            return f"Ошибка вычислений: {exc}"
        except Exception:
            logging.exception("Непредвиденная ошибка калькулятора.")
            return "Непредвиденная ошибка. Попробуйте другой формат."

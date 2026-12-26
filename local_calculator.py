"""Bounded local arithmetic, inspired by githejie/mcp-server-calculator (MIT)."""
import ast
import operator
import re
from fractions import Fraction

OPS={ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,ast.Div:operator.truediv}


def calculate(expression):
    s=expression.strip()
    if not 1<=len(s)<=96 or not re.fullmatch(r'[0-9 .()+*/-]+',s):raise ValueError('invalid expression')
    tree=ast.parse(s,mode='eval')
    if sum(1 for _ in ast.walk(tree))>48:raise ValueError('too many operations')
    def visit(node):
        if isinstance(node,ast.Constant) and type(node.value) in (int,float):
            literal=ast.get_source_segment(s,node)
            if not literal or not re.fullmatch(r'(?:[0-9]+(?:[.][0-9]*)?|[.][0-9]+)',literal):raise ValueError('invalid number')
            return Fraction(literal)
        if isinstance(node,ast.BinOp) and type(node.op) in OPS:return OPS[type(node.op)](visit(node.left),visit(node.right))
        if isinstance(node,ast.UnaryOp) and type(node.op) in (ast.UAdd,ast.USub):
            x=visit(node.operand);return -x if isinstance(node.op,ast.USub) else x
        raise ValueError('unsupported operation')
    return str(visit(tree.body))


def calc_reply(text):
    try:return 'Result: '+calculate(text.split(':',1)[-1])
    except (ValueError,SyntaxError,ZeroDivisionError,RecursionError):return 'Bhai, use numbers, +, -, *, / and parentheses; example calc: (12+3)/5.'

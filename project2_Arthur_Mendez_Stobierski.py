import math
import decimal
import re
import numpy as np
import sympy as sp
import matplotlib.pyplot as plt
from collections import deque

supported_constants = {
   "Pi" : math.pi,
   "e" : math.e
}
#Author: Piotr Stobierski
def shunting_yard(expression):
  '''Converts a standard, in-fix expression to reverse polish notation with shunting yard algorithm'''
  expect_operator = False
  precedence = {
     "+" : 0,
     "-" : 0,
     "*" : 1,
     "/" : 1,
     "^" : 2,
     "ln" : 3,
     "sin" : 3,
     "cos" : 3,
     "tan" : 3,
     "!" : 3,
     "(-)" : 3
  }
  binary_operators = {"+","-","*","/","^"}
  output_queue = deque()
  operator_stack = []
  for element in expression:
    constant = is_constant(element)
    if is_number(element) or constant: #If a number is read, put it directly in output queue
      if expect_operator:
        raise ValueError("Error: invalid sequence of operations")
      if constant:
        output_queue.append(constant)
      else:
        output_queue.append(element)
      expect_operator = True
    else:
      if element == '(': # If a '(' is read, put it directly in operator stack
        if expect_operator:
          raise ValueError("Error: unexpected '(' in input.")
        operator_stack.append(element)
      elif element == ')': # If ')' is read, pop elements off operator stack into output queue until '(' is found
        if not expect_operator:
          raise ValueError("Error: unexpected ')' in input.")
        if '(' in operator_stack:
          while operator_stack[-1] != '(':
            output_queue.append(operator_stack.pop())
          operator_stack.pop()
        else: raise ValueError("Missing '(' in input.")
      elif element not in binary_operators:
        if expect_operator:
          raise ValueError("Error: invalid sequence of operations")
        operator_stack.append(element)
        expect_operator = False
      elif not operator_stack or operator_stack[-1] == '(': # If operator stack is empty or last element is a '(',
        if expect_operator == False and element in binary_operators:
          raise ValueError("Error: first input token after '(' or in general cannot be a binary operator.")
        operator_stack.append(element) # add new operator directly into operator stack
        expect_operator = False
      else: # Otherwise while elements exist in operator stack, last element is not '(', and operator with lower or equal precedence is found,
        if expect_operator == False and element in binary_operators:
          raise ValueError("Error: invalid sequence of operations in middle or end of input.")
        while (operator_stack and operator_stack[-1] != '(' 
          and (precedence[operator_stack[-1]] > precedence[element] 
            or (precedence[operator_stack[-1]] == precedence[element] 
              and element != "^"))):
          output_queue.append(operator_stack.pop())
        operator_stack.append(element)
        expect_operator = False
  while operator_stack: # Once end of input is reached, pop all operators off operator stack into output queue
    output_queue.append(operator_stack.pop())
  if not expect_operator:
     raise ValueError("Error: expression must end with a number.")
  if '(' in output_queue:
     raise ValueError("Error: missing ')' in input.")
  return output_queue

#Author: Piotr Stobierski
def eval_RPN(output_queue):
  '''Evaluate expression in RPN'''
  eval_stack = []
  for i in range(len(output_queue)):
    if is_number(output_queue[0]):
      eval_stack.append(output_queue.popleft())
    else:
      is_unary = True
      operator = output_queue.popleft()
      b = float(eval_stack.pop())
      match operator:
        case "(-)":
            result = -b
        case "ln":
            try:
              result = math.log(b)
            except ValueError:
               raise ValueError(f"Error: ln expects positive value, got {b}")
        case "cos":
          if radian_mode:
            result = math.cos(b)
          else:
            result = math.cos(calc_radians(b))
        case "sin":
          if radian_mode:
            result = math.sin(b)
          else:
            result = math.sin(calc_radians(b))
        case "tan":
          if radian_mode:
            result = math.tan(b)
          else:
            result = math.tan(calc_radians(b))
        case "!":
          decimal_part, integer_part = math.modf(b) 
          if decimal_part != 0.0:
            raise ValueError("Domain Error")
          b = int(b)
          result = print_factorial_result(b)
        case _:
            is_unary = False
      if not is_unary:
        try:
          a = float(eval_stack.pop())
        except IndexError:
          print("Syntax Error")
          return
        match operator:
          case "+":
            result = a + b
          case "-":
            result = a - b
          case "*":
            result = a * b
          case "/":
              result = a / b
          case "^":
            result = power(a, b)
          case _:
            print("Unknown error during evaluation.")
      eval_stack.append(result)
  return eval_stack.pop()

#Author: Daniel Arthur
def numpy_gamma(values):
  """Evaluates the Gamma function for both scalar values and NumPy arrays."""
  scalar_gamma = np.vectorize(math.gamma, otypes=[float])
  return scalar_gamma(values)

#Author: Daniel Arthur
def sample_function(function, x):
  """Returns a new ndarray with resampled y values for the new x range"""

  try: #Everything in the try here handles potential edge cases like zooming out too far
    with np.errstate(over="ignore", invalid="ignore", divide="ignore"):
      y = function(x)
  except (OverflowError, ValueError, ZeroDivisionError):
    y = np.full(x.shape, np.nan)
    for index, value in enumerate(x):
      try:
        with np.errstate(over="ignore", invalid="ignore", divide="ignore"):
          y[index] = function(float(value))
      except (OverflowError, ValueError, ZeroDivisionError):
        continue

  y = np.asarray(y)
  if np.iscomplexobj(y):
    y = np.where(np.isclose(y.imag, 0), y.real, np.nan)
  if y.ndim == 0:
    y = np.full(x.shape, y.item(), dtype=float)
  else:
    y = np.broadcast_to(y, x.shape).astype(float, copy=True)
  y[~np.isfinite(y)] = np.nan
  return y


#Author: Daniel Arthur
def function_from_string(string: str):
  """Returns a tuple containing the simplified function for matplotlib. If syntax is invalid then None is returned"""
  x_sym = sp.Symbol("x")
  x = np.linspace(-10, 10, 100)
  if "x!" in string:
    string = string.replace("x!", "gamma(x+1)")
    x = np.linspace(0, 10, 100)
  try:
    equation = sp.simplify(string)
    f = sp.lambdify(x_sym, equation, modules=[{"gamma": numpy_gamma}, "numpy"],)
    y = sample_function(f, x)
  except (sp.SympifyError, ValueError, TypeError):
    print("Syntax Error(see help for info on syntax)")
    return None
  except KeyError:
     print("Do not divide by 0 or input complex infinites(i.e. zoo)")
     return None
  except IndexError:
     print("Parsing Error. Please make sure you are keeping it to arithmetic operators and trig functions.")
     return None
  except NameError:
     print("Undefined Function Entered. Please make sure you are keeping it to arithmetic operators and trig functions.")
     return None
  except:
    print("Syntax Error(see help for info on syntax)")
    return None
  return y, equation, x

#Author: Daniel Arthur
def graph(function):
  """Plots whatever function of x was inputted provided that the syntax was valid."""
  result = function_from_string(function)
  if result is None: return

  y = result[0]
  equation = result[1]
  x = result[2]

  fig, ax = plt.subplots(num="Graph")
  try:
    line, = ax.plot(x, y, label=f"y = {equation}")
    ax.legend()
    ax.grid(True)

    f = sp.lambdify(sp.Symbol("x"), equation, modules=[{"gamma": numpy_gamma}, "numpy"],)
    previous_x_span = abs(x[-1] - x[0])

    def update_graph(_):
      """Callback function to update graph when the user zooms out"""
      nonlocal previous_x_span #Force use previous_x_span in the scope of graph
      x_min, x_max = ax.get_xlim()
      if not np.isfinite(x_min) or not np.isfinite(x_max) or x_min == x_max:
        return

      visible_x = np.linspace(x_min, x_max, 2000)
      visible_y = sample_function(f, visible_x)
      line.set_data(visible_x, visible_y)
      finite_y = visible_y[np.isfinite(visible_y)]
      current_x_span = abs(x_max - x_min)

      if current_x_span > previous_x_span and finite_y.size:
        if np.max(np.abs(finite_y)) <= np.sqrt(np.finfo(float).max):
          y_min, y_max = np.min(finite_y), np.max(finite_y)
          y_margin = (y_max - y_min) * 0.05
          if y_margin == 0:
            y_margin = max(abs(y_min) * 0.05, 0.5)
          ax.set_ylim(y_min - y_margin, y_max + y_margin)
      previous_x_span = current_x_span
      fig.canvas.draw_idle()

    ax.callbacks.connect("xlim_changed", update_graph)
    plt.show()
  except ValueError:
    print("Syntax Error(see help for info on syntax)")
    return
  except:
     print("Syntax Error(see help for info on syntax)")
     return

#Author: Daniel Arthur
def factorial(n):
    """Returns factorial of the given n."""
    if(type(n) != int or n < 0):
       raise ValueError("Domain Error")
    total = 1
    iteration_count = 0
    while(n > 1):
        if(iteration_count >= 400000): #Likely took 2+ seconds to reach this count so just stop
            raise ValueError
        total *= n
        n -= 1
        iteration_count += 1
    return total

#Author: Daniel Arthur
def print_factorial_result(n):
    """Handles issues with printing the result of factorial"""
    num = 0
    try:
        num = factorial(n)
        if(num < math.pow(10, 6)):
            return num #Number not large enough to justify scientific notation
        else:
            return f"{num:e}" #Print with scientific notation
    except ValueError as e: 
        msg = str(e)
        if("Domain" in msg):
           return "Domain Error"
        else:
            return "Value too large" #Happens when num has too many digits to be converted to a str
    except OverflowError as e:
        d = decimal.Decimal(num) #OverflowError happens when num is too large to convert through f print so decimal is needed
        return f"{d:.2e}"
    except:
        return "Unknown Error"

#Author: Joel Mendez
def power(a,b):
    """ Raise a number to a power, checking for undefined zero-base cases."""
    if a == 0 and b <= 0:
        raise ValueError("Error: Undefined result for 0 raised to a non-positive power")
    try:
        result = a ** b
    except OverflowError:
        raise ValueError("Error: Result too large")
    if isinstance(result, complex):
        raise ValueError("Error: Result is not a real number")
    return result

# Author: Joel Mendez
def add_to_history(history, expression, result):
    """Saves a calculation to the history list."""
    history.append((expression, result))


# Author: Joel Mendez
def show_history(history):
    """Displays all previous calculations."""
    if len(history) == 0:
        print("No history yet.")
    else:
        number = 1

        for entry in history:
            print(f"{number}. {entry[0]} = {entry[1]}")
            number += 1


# Author: Joel Mendez
def clear_history(history):
    """Clears all previous calculations."""
    history.clear()

#Author: Piotr Stobierski
def calc_degrees(radians):
    """Converts and returns a value from radians to degrees"""
    return radians * (180/math.pi)

#Author: Piotr Stobierski
def calc_radians(degrees):
    """Converts and returns a value from degrees to radians"""
    return degrees * (math.pi/180)

#Author: Piotr Stobierski
def is_number(s):
  """Checks if a string is a number and returns the appropriate boolean value."""
  try:
    float(s)
    return True
  except ValueError:
    return False

#Author: Piotr Stobierski
def is_constant(s):
  """Converts string version of constant to numerical value, or returns False."""
  if s in supported_constants:
    return supported_constants[s]
  else:
    return False
   
#Author: Piotr Stobierski
def run_command(user_request):
  """Checks if passed string is a menu command. For all commands except \"exit\", the command is ran and True is returned. Passing in \"exit\" returns False. Otherwise returns None."""
  global radian_mode
  command = user_request.strip().lower()
  if command == "help":
    print("Supported binary operations: addition(+), subtraction(-), multiplication(*), division(/) exponentiation(^)")
    print("Supported unary operations: cosine(cos(num)), sine(sin(num)), tangent(tan(num)), factorial(!(num)), natural log(ln(num))")
    print("To use the unary negative sign, wrap it in parentheses, as such: (-)")
    print("Supported constants: ", end = "")
    print(*supported_constants.keys(), sep = ", ")
    print("Calculator can operate in radians or degrees. To change this, enter \"rad\" or \"deg\".")
    print("Current behavior is in radians.") if radian_mode else print("Current behavior is in degrees.")
    print("When graphing be sure to input arithmetic operators in Python syntax. Ex: To graph y = 2x simply input 2 * x. Do not input any complex values.")
    print("Enter \"history\" to see your past calculations, or \"clear\" to erase them.")
    return 1
  elif command == "exit":
    return 0
  elif command == "rad":
    radian_mode = True
    print("Input set to radians for trigonometric functions.")
    return 1
  elif command == "deg":
    radian_mode = False
    print("Input set to degrees for trigonometric functions.")
    return 1
  elif command == "graph":
    function = input("Enter function: ")
    replaced_function = function.replace("^","**")
    graph(replaced_function)
    return 1
  elif command == "history":
    show_history(history)
    return 1
  elif command == "clear":
    clear_history(history)
    print("History cleared.")
    return 1

#author: Piotr Stobierski
def parse_expression(user_request):
  '''Parses user input string and returns a list.'''
  #Regex expression obtained with use of AI
  parsed_request = re.findall(r"\(-\)|Pi|e|(?i:ln|sin|cos|tan)|\d+(?:\.\d*)?|\.\d+|[()/*\-+!^]", user_request)
  parsed_string = ""
  for token in parsed_request:
     parsed_string += token
  if "".join(user_request.split()) == parsed_string:
    return parsed_request
  else:
     raise ValueError("Unrecognized characters present in input.")

#Author: Piotr Stobierski
radian_mode = True
history = []
print("Hello! Welcome to the python terminal calculator.")
while True:
  user_request = input("Enter any operation to see its result (or enter \"help\" to see instructions), or \"exit\" to quit.\n")
  command_ran = run_command(user_request)
  if command_ran:
    continue
  elif command_ran == False:
    break
  try:
    expression = parse_expression(user_request)
    if expression == None:
      print("No mathematical expression detected.")
      continue
    rpn_expression = shunting_yard(expression)
    result = eval_RPN(rpn_expression)
  except ValueError as e:
    print(e)
    continue
  except ZeroDivisionError:
    print("Error: division by zero.")
    continue
  if result is not None:
    print("Your result is:", result)
    if is_number(str(result)):
      add_to_history(history, user_request.strip(), result)

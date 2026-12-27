# Bibo grammar overview

This is a compact reference for the syntax accepted by Bibo 2.2.0. It describes the shape of the language, not every semantic rule; the full guide is in [`language.md`](language.md). Keywords are reserved and cannot be used as names; `raise` is a soft keyword so old programs can still use it as a name.

## Program structure

```
program        = { statement } ;
statement      = simple_statement | compound_statement ;
```

Newlines separate statements. A statement can continue on the next line after an operator, inside brackets `( )` or `[ ]`, or inside a map literal `{ }` when it is an expression. Blocks always use braces.

## Statements

```
simple_statement =
    assignment
  | augmented_assignment
  | index_assignment
  | expression
  | "return" [ expression ]
  | "break" | "continue"
  | "import" module_name [ "as" identifier ]
  | "from" module_name "import" name_list ;

compound_statement =
    block
  | if_statement
  | while_statement
  | for_statement
  | function_definition
  | try_statement ;

block            = "{" { statement } "}" ;
if_statement     = "if" expression block { "elif" expression block } [ "else" block ] ;
while_statement  = "while" expression block ;
for_statement    = "for" target "in" expression block ;
function_definition = "fn" identifier "(" [ parameters ] ")" block ;
parameters       = parameter { "," parameter } [ "," ] ;
parameter        = identifier [ "=" expression ] ;
try_statement    = "try" block
                   [ "catch" identifier block ]
                   [ "finally" block ] ;
```

A `try` needs at least a `catch` or a `finally`. `elif` and `else` are also accepted in the `else if` spelling used by older examples.

## Targets and assignment

```
target           = identifier | index_target | unpack_target ;
index_target     = target "[" expression "]" ;
unpack_target    = identifier { "," identifier } ;
```

Assignments are statements, not expressions. `x = y = 1` is not valid. Augmented assignments include `+=`, `-=`, `*=`, `/=`, `%=`, `**=`, `&=`, `|=`, `^=`, `<<=` and `>>=`. Slice and index assignment use `target[start:end:step] = value` for lists and `target[index] = value` for lists and maps.

## Expressions

From lowest to highest precedence:

```
expression       = or_expression ;
or_expression    = and_expression { "or" and_expression } ;
and_expression   = not_expression { "and" not_expression } ;
not_expression   = "not" not_expression | comparison ;
comparison       = bit_or { compare_op bit_or } ;       # chainable
compare_op       = "==" | "!=" | "<" | "<=" | ">" | ">=" | "in" | "not" "in" ;
bit_or           = bit_xor { "|" bit_xor } ;
bit_xor          = bit_and { "^" bit_and } ;
bit_and          = shift { "&" shift } ;
shift            = additive { ( "<<" | ">>" ) additive } ;
additive         = multiplicative { ( "+" | "-" ) multiplicative } ;
multiplicative   = unary { ( "*" | "/" | "%" ) unary } ;
unary            = ( "-" | "+" | "~" | "not" ) unary | power ;
power            = postfix [ "**" unary ] ;
postfix          = primary { call | index | member } ;
call             = "(" [ arguments ] ")" ;
arguments        = expression { "," expression } [ "," ] ;
index            = "[" [ expression ] [ ":" [ expression ] [ ":" [ expression ] ] ] "]" ;
member           = "." identifier ;
primary          = literal | identifier | "(" expression ")" | list | map | set | f_string ;
```

Maps use string keys and `:` between key and value. An empty `{}` is an empty map; `{1, 2}` is a set literal. List literals use `[ ]`. `true`, `false` and `null` (also `True`, `False`, `None`) are literals.

## Literals and names

- Numbers: integers and floats such as `42`, `3.14`.
- Strings: single or double quoted, triple-quoted multi-line strings, and f-strings such as `f"Hello {name}"`. Bibo joins text with `+` or f-strings; commas in `print` add spaces.
- Lists: `[1, 2, 3]`; sets: `{1, 2}`, `set()`; maps: `{"key": value}`.
- Identifiers may contain Unicode letters. Names starting with an underscore are private to a module when imported.
- No anonymous functions, lambdas, keyword arguments for calls, classes or objects.

## Modules

`import name`, `import name as alias` and `from name import a, b` are supported. `from name import *` is not supported. Circular imports are rejected. Standard library modules live in `bibo/lib/`; local modules are `.bibo` files next to the running program.

## Errors

Syntax errors report the file, line, column and source line before the program runs. Runtime errors include a call trace across Bibo frames. `try` / `catch` catches runtime errors as a message string; `finally` runs on every exit. Use `error(message)` to raise a new runtime error. `exit(code)` ends the process with an exit code.

## Compatibility notes

Bibo 2.2.0 adds package folders with dotted imports (`import pkg.mod`, `from pkg.mod import name`) and test helpers (`test`, `assert_equal`, and friends); `bibo lint`, `bibo fmt`, the language server and project test files live in the tooling. Bibo 2.1.0 added `raise value` and `raise(value)`, structured error values in `catch` variables (still string-compatible), and binary helpers in `files`. The 2.0.0 changes remain: `web.sessions` requires an explicit secret of at least 32 characters, sessions expire on the server, response headers reject line breaks, and `web.fetch` only allows HTTP(S) URLs with a body size limit. See [`language.md`](language.md) and [`web.md`](web.md).

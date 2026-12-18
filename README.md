# LMaRC en Logisim

Computadora en Logisim inspirada en la serie
[**Let's Make a Redstone Computer!**](https://www.youtube.com/playlist?list=PL5LiOvrbVo8nPTtdXAdSmDWzu85zzdgRT)
de [**mattbatwings**](https://www.youtube.com/@mattbatwings).

El lenguaje ensamblador y el ensamblador original (`assembler.py`) provienen
del trabajo de mattbatwings presentado en esa serie. El crédito del diseño
original y de la base de ensamblaje corresponde a mattbatwings. Este proyecto adapta esa
computadora a Logisim y agrega herramientas para generar las imágenes de ROM,
incluido el compilador limitado de Python de texto.

El circuito de la computadora está en [`project/LMaRC.circ`](project/LMaRC.circ).
Abre ese archivo con Logisim-evolution para cargar y ejecutar los programas.

## Escribir código ensamblador

Crea un archivo `.as` dentro de `programs/`. Escribe una instrucción por línea,
separa los operandos con espacios y usa `;`, `#` o `/` para comentarios.
Las etiquetas comienzan con punto; las constantes se declaran con `define`.
Este ejemplo suma 5 + 4 + 3 + 2 + 1 y guarda 15 en la dirección 0 de RAM:

```asm
define inicio 5
        ldi r1 inicio
        ldi r2 0
.sumar  add r2 r1 r2
        dec r1
        brh notzero .sumar
        ldi r3 0
        str r3 r2 0
        hlt
```

Guárdalo, por ejemplo, como `programs/suma.as`. Desde esta carpeta, genera
el binario y después la ROM:

```bash
mkdir -p build/suma
python3 assembler.py programs/suma.as build/suma/suma.bin
python3 logisim_converter.py build/suma/suma.bin structures/Inst_memory.structure build/suma/Inst_memory
```

Carga `build/suma/Inst_memory` en la ROM **Inst_Memory** de Logisim y el archivo
`OPCODE` en la ROM **Opcode**. Reinicia el circuito y ejecútalo hasta `hlt`.
Inspecciona la dirección 0 de la memoria de datos para ver el resultado.

### Instrucciones y operandos

Los registros son `r0` a `r15`; `r0` representa cero en el diseño original.
Los valores de datos son de 8 bits y las instrucciones de 16 bits.

| Sintaxis | Uso |
|---|---|
| `nop`, `hlt` | No hacer nada / detener la CPU. |
| `ldi rX valor` | Cargar un inmediato en un registro. |
| `adi rX valor` | Sumar un inmediato al registro. |
| `add rA rB rC`, `sub rA rB rC` | Sumar o restar; guardar el resultado en `rC`. |
| `nor rA rB rC`, `and rA rB rC`, `xor rA rB rC` | Operaciones de bits. |
| `rsh rA rC` | Desplazar un bit a la derecha. |
| `jmp .etiqueta` | Saltar a una etiqueta. |
| `brh condicion .etiqueta` | Saltar según las banderas de la CPU. |
| `cal .etiqueta`, `ret` | Llamar a una subrutina / retornar. |
| `lod rBase rDestino offset` | Leer RAM en `rBase + offset`. |
| `str rBase rDato offset` | Escribir RAM en `rBase + offset`. |

Las condiciones incluyen `zero` / `notzero` y `carry` / `notcarry` (también
`eq`, `ne`, `ge`, `lt`). Las comparaciones de orden se basan en acarreo;
no deben interpretarse como comparaciones con signo de Python.

También se admiten las pseudoinstrucciones `cmp rA rB`, `mov rA rDestino`,
`lsh rA rDestino`, `inc rX`, `dec rX`, `not rA rDestino` y `neg rA rDestino`.
Cada una se traduce a una instrucción real. Por ejemplo, `cmp` usa `sub`
con destino `r0` para actualizar las banderas.

### Límites del ensamblador actual

- La ROM tiene 1024 posiciones, de `0` a `1023`. No excedas 1024 instrucciones:
  el conversor actual no avisa si recorta un programa demasiado grande.
- `ldi` y `adi` aceptan inmediatos de `-128` a `255`; el resultado almacenado
  ocupa 8 bits.
- El desplazamiento de `lod` y `str` va de `-8` a `7`; si se omite, vale cero.
- Los operandos numéricos aceptan decimal, `0x` hexadecimal y `0b` binario.
  Las constantes de `define` deben escribirse en decimal en esta versión.
- Los símbolos de periféricos que reconoce el ensamblador no agregan esos
  periféricos al circuito: la versión inspeccionada solo tiene RAM.

`programs/test.as` contiene otro ejemplo: ordenamiento por intercambios.
`python3 main.py` compila ese archivo y reemplaza `programs/test.bin` e
`Inst_memory` en la raíz del proyecto.

## Python → ensamblador → Inst_memory

Desde esta carpeta:

```bash
python3 python_to_rom.py programs/hello.py
```

Genera en `build/hello/`:

- `Inst_memory`: ROM de instrucciones para Logisim, 1024 palabras de 16 bits.
- `Inst_memory.as`: ensamblador generado.
- `Inst_memory.bin`: instrucciones binarias en big-endian.
- `Inst_memory.txt`: texto previsto, para inspección; no es una simulación del circuito.

Para elegir la ROM de destino:

```bash
python3 python_to_rom.py programs/hello.py -o build/saludo/Inst_memory
```

Se reutilizan `assembler.py` y `logisim_converter.py`. No se ejecuta el Python
de entrada. No se cambia el `Inst_memory` anterior salvo que lo elijas como salida.
Los nombres de los archivos de entrada y salida pueden ser rutas absolutas.

## Qué Python acepta

Este es un compilador pequeño de programas de texto, no un compilador de Python
completo. Acepta cadenas, variables de texto, `+`, repetición con entero literal
no negativo, `print(...)` con `sep` y `end`, comentarios y `pass`:

```python
nombre = "world"
saludo = "Hello, " + nombre + "!"
print(saludo)
print("ha" * 3, end="!")
```

Rechaza explícitamente funciones, imports, bucles, condiciones, listas,
operaciones numéricas y otras construcciones aún no implementadas. Las cadenas
se resuelven al compilar; no hay un intérprete Python dentro de la CPU.

## Cómo ver Hello, world!

En Logisim, carga `build/hello/Inst_memory` en la ROM **Inst_Memory** usando su
opción de cargar imagen. Carga también el archivo `OPCODE` de esta carpeta en
la ROM **Opcode**, porque el circuito vecino tiene una tabla embebida incompleta.
Reinicia el circuito (PC en cero) y ejecuta hasta `hlt`.

El programa escribe los bytes UTF-8 en RAM desde la dirección 0 y agrega un cero
terminador. Para el ejemplo, las direcciones 0..14 deben contener:

```text
48 65 6c 6c 6f 2c 20 77 6f 72 6c 64 21 0a 00
 H  e  l  l  o  ,     w  o  r  l  d  ! LF NUL
```

El circuito `project/LMaRC.circ` inspeccionado tiene RAM, pero **no implementa
una pantalla de texto ni los puertos write_char/buffer_chars**. Por eso la salida
de `print` se guarda en memoria; cargar la ROM no hace aparecer texto en pantalla.
Haría falta agregar un periférico para mostrarlo automáticamente. El alfabeto
especial del ensamblador tampoco permite representar exactamente mayúsculas y coma;
este compilador usa bytes UTF-8 numéricos para conservar el saludo original.

La salida completa admite hasta 239 bytes, más el cero terminador. No se usan
las direcciones 240..255, reservadas para puertos. Cada byte genera `ldi`, `str`
y (salvo el último) `inc`; el programa también termina con `hlt`.

## Verificación

```bash
python3 -I test_python_to_rom.py
```

Las pruebas ejecutan el binario generado en un modelo mínimo de las instrucciones
usadas y verifican los bytes escritos, el final del programa, los errores y la ROM.
Esto no sustituye una simulación eléctrica de Logisim.

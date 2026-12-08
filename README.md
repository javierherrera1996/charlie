<div align="center">

<img src="docs/img/banner.svg" alt="CHARLIE: chatea con tu plata" width="100%">

**Le preguntas a tu plata lo que quieras y te responde con tus números reales.**<br>
CHARLIE lee las alertas de tus bancos en Gmail, las ordena en un Google Sheet tuyo y conversa contigo dentro de Claude.

[Instálalo](#-instálalo-en-3-pasos) · [Cómo funciona](#-cómo-funciona) · [Qué preguntarle](#-qué-le-puedes-preguntar) · [Privacidad](#-privacidad) · [En tu computador](#-prefieres-tenerlo-en-tu-computador)

![Hecho para Colombia](https://img.shields.io/badge/hecho%20para-Colombia%20🇨🇴-FCD116)
![Plugin de Claude](https://img.shields.io/badge/plugin%20de-Claude-D97757)
![Sin instalar nada](https://img.shields.io/badge/sin%20instalar-nada-0a7a54)
![Licencia MIT](https://img.shields.io/badge/licencia-MIT-555555)

<br>

<img src="docs/img/conversacion.svg" alt="Conversación de ejemplo: ¿cuánto puedo gastar hasta el sueldo? $122.500 por día. ¿Y si abono $500.000 al mes a la tarjeta? Sales en abril y te ahorras $310.000 en intereses." width="760">

</div>

## ✨ Qué hace

| | |
|---|---|
| 💸 **Te dice cuánto puedes gastar hoy** | Lo que tienes libre por día hasta el sueldo, después de lo que falta pagar. |
| 🧮 **Simula antes de que decidas** | *¿Me alcanza para el viaje? ¿Y si abono a la tarjeta? ¿Cuánto ahorro si cancelo Netflix?* |
| 📅 **No deja que se te pase un pago** | Arriendo, tarjetas, créditos y suscripciones, con aviso antes de que venzan. |
| 🧠 **Aprende de ti** | Le dices *"eso de $450 mil fue el parqueadero"* y la próxima vez lo clasifica solo. |

## ⚡ Instálalo en 3 pasos

Necesitas Claude **Pro o Max** y que tus bancos te manden las alertas de cada movimiento a tu Gmail.

1. **Conecta tu Google.** En [Personalizar → Conectores](https://claude.ai/customize/connectors) conecta **Gmail** y **Google Drive** (y **Google Sheets** si te aparece aparte). En Configuración → Capacidades activa la **ejecución de código**.
2. **Agrega CHARLIE.** En [Personalizar → Plugins](https://claude.ai/customize/plugins) → Agregar → Agregar marketplace, escribe `javierherrera1996/charlie` e instala **CHARLIE**.
3. **Empieza.** En un chat nuevo escribe **`/charlie:empezar`**. En unos 10 minutos tienes tu Sheet y cuánto puedes gastar por día.

Guía paso a paso: [**Instala CHARLIE**](https://claude.ai/artifact/PH8CtsBp6vujgkGYrXLUyY). En Claude Code: `/plugin marketplace add javierherrera1996/charlie` y `/plugin install charlie@charlie`.

| Comando | Qué hace |
|---|---|
| `/charlie:empezar` | La primera configuración: tus bancos, tus cuentas, tu sueldo y tu Sheet |
| `/charlie:actualizar` | Trae las alertas nuevas y pone tu Sheet al día |
| `/charlie:informe` | Te manda el resumen de la semana a tu correo |
| `/charlie:tablero` | Crea tu tablero para verlo desde el computador o el celular |

Para que se actualice solo, crea en **Programadas** una tarea diaria que diga *"Actualiza mis finanzas"*.

## 🔄 Cómo funciona

<p align="center"><img src="docs/img/como-funciona.svg" alt="Tu Gmail con las alertas de tus bancos → el motor clasifica y hace las cuentas → todo queda en tu Google Sheet → tú le preguntas a CHARLIE. Lo que le corriges lo aprende como regla." width="100%"></p>

Las cifras las calcula un motor en Python que corre dentro de tu Claude. Claude te las explica, pero no las inventa ni las calcula de cabeza.

## 💬 Qué le puedes preguntar

| Le dices | Te responde |
|---|---|
| *¿Cuánto puedo gastar?* | Lo que tienes libre por día hasta el sueldo, con el cálculo |
| *¿Cómo voy este mes?* | Lo que llevas gastado contra tu techo, por categoría |
| *¿Qué me toca pagar esta semana?* | Lo que vence, con montos |
| *¿Me alcanza para un viaje de $3 M en marzo?* | Si te alcanza, cuánto guardar por mes y qué recortar |
| *Si abono $1 M extra al mes, ¿cuándo salgo de deudas?* | La fecha nueva y cuánto te ahorras en intereses |
| *¿Qué suscripciones debería cancelar?* | Cuánto pagas en cada una |
| *Eso de $300 mil fue el mercado* | Lo corrige y crea una regla para la próxima |

## 🏦 Bancos

Las alertas de **Bancolombia** y **Davivienda** las entiende el motor directamente. Con **Nu, RappiPay, Nequi, Daviplata, BBVA, Banco de Bogotá, Colpatria, Lulo, Addi** y los demás, Claude abre cada alerta y le pasa el movimiento al motor. Trii, Tyba, Littio y los CDTs van con su saldo a mano. El catálogo completo está en [`bancos.md`](skill/mis-finanzas/bancos.md).

¿Tu banco no te manda alertas al correo? Actívalas en la app del banco. Mientras tanto CHARLIE trabaja con el saldo que le digas.

## 🔒 Privacidad

- **Todo queda en tu cuenta**: tus correos en tu Gmail y tus cifras en tu Google Sheet. Este repo no guarda nada tuyo y no hay servidores de terceros.
- CHARLIE **lee** las alertas de tus bancos. Los únicos correos que manda son tus avisos e informes, y te los manda a ti.
- Nunca te pide claves del banco ni contraseñas en el chat.
- Si te inscribes en la lista de usuarios: [aviso de privacidad](docs/privacidad.md).

## 💻 ¿Prefieres tenerlo en tu computador?

La versión para Mac con Claude Code hace algo más: abre los **extractos en PDF** con su clave, guarda **años de historia**, te escribe el día que te pagan y se actualiza sola cada vez que prendes el Mac. Está en [`local/`](local) y tiene [su propia guía](local/README.md).

## 🧩 Qué hay en este repo

```
charlie/
├── plugins/charlie/   el plugin que instala Claude (se genera solo: no se edita a mano)
├── skill/             de donde sale el plugin: la skill, el motor, los comandos y el empaquetador
├── local/             la versión para tu computador (Claude Code en un Mac)
├── docs/              guías, privacidad, piloto e imágenes
└── tests/             pruebas con datos inventados
```

<details>
<summary><b>🛠️ Para quien quiera cambiar el código</b></summary>

```bash
python3 skill/empaquetar.py                 # rearma plugins/charlie/ desde skill/ y local/
python3 -m venv .venv && .venv/bin/pip install -r local/requirements.txt
.venv/bin/python -m unittest discover -s tests
```

- El motor del plugin usa solo la librería estándar de Python (en Claude no se instalan paquetes) y debe correr en 3.9.
- Cada cambio en `skill/` o en los módulos del motor en `local/` se empaqueta y se sube junto con `plugins/`. Si se te olvida, `tests/test_plugin_repo.py` falla.
- La versión va en `skill/plugin/.claude-plugin/plugin.json`, en `.claude-plugin/marketplace.json` y al final de `skill/mis-finanzas/SKILL.md`.
- Las reglas completas para Claude están en [`CLAUDE.md`](CLAUDE.md).
</details>

## Licencia

[MIT](LICENSE): úsalo, cámbialo y compártelo, manteniendo el aviso de copyright.

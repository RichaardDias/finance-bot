from groq import Groq
from app.core.config import settings
from app.schemas.gasto_schema import (
    ExtraccionGasto, 
    ConsultaGasto, 
    ExtraccionGastoFijo,
    ConsultaGastoFijo
)
from groq.types.chat import ChatCompletionSystemMessageParam, ChatCompletionUserMessageParam
import json

client = Groq(api_key=settings.groq_api_key)

# Un solo lugar donde vive el nombre del modelo. Estaba repetido en las
# cuatro llamadas, asi que el dia que Groq lo retiro hubo que cambiarlo en
# cuatro sitios. Se configura con GROQ_MODEL; ver app/core/config.py.
MODELO = settings.groq_model

def extraer_consulta(texto_usuario: str) -> ConsultaGasto:
    """
    Analiza una pregunta y extrae tipo, categoria y periodo de tiempo.
    """

    prompt_sistema = """Você é um assistente especializado em analisar perguntas sobre gastos pessoais no Brasil.

Extraia a intenção da pergunta e retorne SOMENTE um JSON válido, sem texto adicional:

{
    "tipo": "total_general" | "por_categoria" | "desglose" | "desglose_categoria",
    "categoria": "comida" | "pasaje" | "cuidado_personal" | "servicios" | "salud" | "salidas" | "ahorros" | "pedidos" | "pagos" | "otros" | null,
    "periodo": "hoy" | "ayer" | "esta_semana" | "semana_pasada" | "este_mes" | "mes_pasado",
    "dia_especifico": <número de 1 a 31 ou null>
}

Regras para "tipo":
- Pergunta sobre uma categoria específica ("Quanto gastei com alimentação?") -> "por_categoria" e categoria correspondente.
- Detalhamento de uma categoria ("Detalhe meus gastos com saúde") -> "desglose_categoria" e categoria correspondente.
- Total sem categoria ("Quanto gastei?") -> "total_general" e categoria = null.
- Resumo geral ("Onde gastei meu dinheiro?", "Mostre meu resumo") -> "desglose" e categoria = null.

Regras para "periodo":
- Se não mencionar período nem dia específico -> "este_mes".
- "hoje" -> "hoy".
- "ontem" -> "ayer".
- "esta semana" ou "na semana" -> "esta_semana".
- "semana passada" -> "semana_pasada".
- "este mês" ou "neste mês" -> "este_mes".
- "mês passado" -> "mes_pasado".

Regras para "dia_especifico":
- Se mencionar um dia específico do mês ("dia 15", "no dia 3", "dia 20 deste mês") -> dia_especifico = esse número.
- Se não mencionar um dia específico -> null.
- Quando mencionar um dia, mantenha "este_mes" como período padrão. O dia específico tem prioridade.

IMPORTANTE:
- Retorne somente JSON válido.
- Não traduza nem altere os identificadores internos das categorias.
- Não invente valores ou informações.
"""

    messages = [
        ChatCompletionSystemMessageParam(role="system", content=prompt_sistema),
        ChatCompletionUserMessageParam(role="user", content=texto_usuario),
    ]

    respuesta = client.chat.completions.create(
        model=MODELO,
        messages=messages,
        response_format={"type": "json_object"},
    )

    datos = json.loads(respuesta.choices[0].message.content)
    return ConsultaGasto(**datos)

def extraer_gastos(texto_usuario: str) -> list[ExtraccionGasto]:
    """
    Util para extraer multiples gastos, el prompt le pide a Groq un array JSON con todos los gastos detectados.
    """
    prompt_sistema = """
Você é um assistente que interpreta perguntas sobre gastos fixos já cadastrados pelo usuário.

Retorne SOMENTE este JSON válido, sem texto adicional:

{
    "termino": "<palavra-chave do pagamento procurado ou null>",
    "categoria": "comida" | "pasaje" | "cuidado_personal" | "servicios" | "salud" | "salidas" | "ahorros" | "pedidos" | "pagos" | "otros" | null
}

Regras:
- "termino" deve ser a palavra mais característica do pagamento procurado.
- Exemplo: "Quando pago o empréstimo do banco?" -> "empréstimo".
- Exemplo: "Quando vence minha Netflix?" -> "netflix".
- Se a pergunta for geral ("Quais são minhas contas fixas?", "O que preciso pagar este mês?"), use termino = null e categoria = null.
- Se perguntar sobre um grupo ("Minhas assinaturas", "Minhas parcelas"), use termino = null e informe a categoria correspondente.
- Nunca invente um termo se o usuário não mencionar um pagamento específico.
- Não altere os identificadores internos das categorias.
"""

    messages = [
        ChatCompletionSystemMessageParam(role="system", content=prompt_sistema),
        ChatCompletionUserMessageParam(role="user", content=texto_usuario),
    ]

    respuesta = client.chat.completions.create(model=MODELO,
                                               messages=messages,
                                               response_format={"type":"json_object"}
                                               )
    
    datos = json.loads(respuesta.choices[0].message.content)

    return [ExtraccionGasto(**g) for g in datos["gastos"]]

def extraer_gasto_fijo(texto_usuario: str) -> ExtraccionGastoFijo:
    """
    Extrae un pago recurrente: "Netflix los 12 de cada mes por $10."
    """
    prompt_sistema = """
Você é um assistente especializado em identificar despesas pessoais em mensagens de WhatsApp no Brasil.

Extraia TODOS os gastos mencionados e retorne SOMENTE este JSON, sem texto adicional:

{
    "gastos": [
        {
            "monto": <número>,
            "categoria": "<categoria>",
            "descripcion": "<descrição breve>"
        }
    ]
}

Regras:
- Se houver apenas um gasto, retorne um array com um único elemento.
- As categorias válidas são exatamente:
  comida, pasaje, cuidado_personal, servicios, salud,
  salidas, ahorros, pedidos, pagos, otros.
- Não traduza nem altere os identificadores internos das categorias.
- Interprete valores em reais (R$).
- Exemplos: "gastei 35 reais no almoço", "paguei R$ 120 de internet".
- Ignore símbolos de moeda e separadores de milhares ao extrair o valor.
- Se não conseguir identificar o valor de algum gasto, use null.
- Não invente valores, categorias ou descrições.
"""

    messages = [
        ChatCompletionSystemMessageParam(role="system", content=prompt_sistema),
        ChatCompletionUserMessageParam(role="user", content=texto_usuario),
    ]

    respuesta = client.chat.completions.create(
        model=MODELO,
        messages=messages,
        response_format={"type": "json_object"},
    )

    return ExtraccionGastoFijo.model_validate_json(respuesta.choices[0].message.content)

def extraer_consulta_gasto_fijo(texto_usuario: str) -> ConsultaGastoFijo:
    """
    Analiza 'cuando debo pagar el prestamo del BHD? -> termino = BHD.
    """

    prompt_sistema = """
Você é um assistente especializado em identificar gastos fixos recorrentes no Brasil, como assinaturas, empréstimos, aluguel e contas mensais.

Retorne SOMENTE este JSON válido, sem texto adicional:

{
    "monto": <número>,
    "categoria": "comida" | "pasaje" | "cuidado_personal" | "servicios" | "salud" | "salidas" | "ahorros" | "pedidos" | "pagos" | "otros",
    "descripcion": "<nome curto do pagamento>",
    "dia_mes": <número de 1 a 31>
}

Regras:
- "dia_mes" representa o dia do mês em que o pagamento vence.
- "todo dia 12" ou "dia 12 de cada mês" -> 12.
- Ignore símbolos de moeda e separadores de milhares.
- Exemplo: "R$ 2.000" -> 2000.
- Empréstimos, cartões de crédito e parcelas -> categoria "pagos".
- Assinaturas digitais, como Netflix e Spotify -> categoria "servicios".
- Aluguel, água, luz e internet -> categoria "servicios".
- A descrição deve ser curta, sem incluir valor ou data.
- Não altere os identificadores internos das categorias.
- Não invente informações.
"""

    messages = [
        ChatCompletionSystemMessageParam(role="system", content=prompt_sistema),
        ChatCompletionUserMessageParam(role="user", content=texto_usuario)
    ]

    respuesta = client.chat.completions.create(
        model=MODELO,
        messages=messages,
        response_format={"type": "json_object"},
    )

    datos = json.loads(respuesta.choices[0].message.content)
    return ConsultaGastoFijo(**datos)

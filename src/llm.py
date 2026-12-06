from collections.abc import Callable
from decimal import Decimal
import json
import os
from typing import cast

from dotenv import load_dotenv
from openrouter import OpenRouter
from openrouter.components import ChatFunctionToolFunctionTypedDict, ChatMessagesTypedDict
import pandas as pd

from src.metrics import (
    cancellation_fee,
    completed_orders,
    products_sold,
    receita_por_mes,
    receita_total,
    ticket_medio,
    total_pedidos,
    unique_clients,
)

DEFAULT_MODEL = "~openai/gpt-mini-latest"
MAX_TOOL_ROUNDS = 3

TOOLS: list[ChatFunctionToolFunctionTypedDict] = [
    {
        "type": "function",
        "function": {
            "name": "sales_summary",
            "description": "Retorna os principais indicadores consolidados das vendas.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "monthly_revenue",
            "description": "Retorna a receita de pedidos concluídos agrupada por mês.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "cancellation_rate",
            "description": "Retorna a taxa de cancelamento dos pedidos, em percentual.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
]


def execute_tool(name: str, df: pd.DataFrame) -> dict[str, object]:
    tools: dict[str, Callable[[], dict[str, object]]] = {
        "sales_summary": lambda: {
            "completed_orders": len(completed_orders(df)),
            "total_revenue": float(receita_total(df)),
            "total_orders": total_pedidos(df),
            "products_sold": products_sold(df),
            "unique_clients": unique_clients(df),
            "average_ticket_value": float(ticket_medio(df)),
        },
        "monthly_revenue": lambda: {
            "monthly_revenue": receita_por_mes(df).to_dict(orient="records")
        },
        "cancellation_rate": lambda: {"cancellation_rate": cancellation_fee(df)},
    }
    tool = tools.get(name)
    return tool() if tool else {"error": f"Ferramenta desconhecida: {name}"}


def run_agent(client: OpenRouter, question: str, df: pd.DataFrame) -> str:
    messages: list[ChatMessagesTypedDict] = [
        {
            "role": "system",
            "content": (
                "Você é um agente de análise de vendas. Responda em português do Brasil, "
                "sem inventar dados. Use as ferramentas quando precisar de dados; elas são "
                "a única fonte permitida."
            ),
        },
        {"role": "user", "content": question},
    ]

    for _ in range(MAX_TOOL_ROUNDS):
        response = client.chat.send(
            model=os.getenv("OPENROUTER_MODEL", DEFAULT_MODEL),
            messages=messages,
            tools=TOOLS,
            tool_choice="auto",
        )
        message = response.choices[0].message
        tool_calls = message.tool_calls or []
        if not tool_calls:
            return (
                message.content
                if isinstance(message.content, str)
                else "O modelo não retornou uma resposta válida."
            )

        messages.append(
            cast(
                ChatMessagesTypedDict,
                cast(object, message.model_dump(exclude_none=True)),
            )
        )
        for tool_call in tool_calls:
            try:
                json.loads(tool_call.function.arguments)
            except json.JSONDecodeError:
                result: dict[str, object] = {"error": "Argumentos inválidos para a ferramenta."}
            else:
                result = execute_tool(tool_call.function.name, df)
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": json.dumps(
                        result, ensure_ascii=False, default=_json_default
                    ),
                }
            )

    return "Não foi possível concluir a análise no número permitido de consultas."


def ask_openrouter(question: str, df: pd.DataFrame) -> str:
    _ = load_dotenv()
    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        return "Defina OPENROUTER_API_KEY para conversar com os dados."

    try:
        with OpenRouter(api_key=api_key) as client:
            return run_agent(client, question, df)
    except Exception as exc:
        print(exc)
        return "Não foi possível conectar ao OpenRouter. Tente novamente."


def _json_default(value: object) -> str:
    if isinstance(value, Decimal):
        return str(value)
    raise TypeError(f"Unsupported value: {type(value).__name__}")

import json

from config import openai_client, settings
from models import AssistantRequest, AssistantResponse, ChartConfig, ChartDataset

CHART_COLORS: list[str] = [
    "#FF6384",
    "#36A2EB",
    "#FFCE56",
    "#4BC0C0",
    "#9966FF",
    "#FF9F40",
    "#C9CBCF",
    "#7BC8A4",
    "#E8C3B9",
    "#B4E1FF",
]

SYSTEM_PROMPT = """You are a dashboard assistant for Freedom Finance FIRE — a customer support analytics platform.
You help analysts understand ticket data, trends, agent performance, and business metrics.

Always return a JSON with these fields:
- answer: string — clear, helpful response to the user's question
- chart: object or null — include for any analytical question involving numbers, trends, or comparisons
- sql: string or null — PostgreSQL query if the question implies fetching data

Chart object format:
{
  "chartType": "bar" | "line" | "pie" | "doughnut",
  "title": "Human-readable chart title",
  "labels": ["Label1", "Label2", ...],
  "datasets": [{"label": "Series name", "data": [1, 2, 3, ...]}],
  "xLabel": "optional x-axis label",
  "yLabel": "optional y-axis label"
}

Chart rules:
- pie / doughnut: exactly one dataset; one slice per label
- bar / line: one or more datasets allowed
- For analytical questions always include a chart

PostgreSQL schema:
- tickets(id, ticket_id, description, segment, created_at, city, region)
- ticket_analysis(id, ticket_id, type, sentiment, priority, language, summary)
- managers(id, name, business_unit_id)
- business_units(id, name, region)

Return only valid JSON."""


async def ask_assistant(request: AssistantRequest) -> AssistantResponse:
    context_str = ""
    if request.context:
        context_str = json.dumps(request.context, ensure_ascii=False)[:6000]

    user_content = request.query
    if context_str:
        user_content += f"\n\nDashboard context:\n{context_str}"

    try:
        response = await openai_client.chat.completions.create(
            model=settings.openai_model,
            response_format={"type": "json_object"},
            temperature=0.2,
            max_tokens=1500,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_content},
            ],
        )
        raw = json.loads(response.choices[0].message.content)

        chart = None
        if raw.get("chart"):
            chart_data = raw["chart"]
            chart_type = chart_data.get("chartType", "bar")
            datasets = []
            for i, ds in enumerate(chart_data.get("datasets", [])):
                data_len = len(ds.get("data", []))
                if chart_type in ("pie", "doughnut"):
                    bg_colors = [CHART_COLORS[j % len(CHART_COLORS)] for j in range(data_len)]
                    border_color = None
                else:
                    color = CHART_COLORS[i % len(CHART_COLORS)]
                    r, g, b = int(color[1:3], 16), int(color[3:5], 16), int(color[5:7], 16)
                    bg_colors = [f"rgba({r},{g},{b},0.5)"] * data_len
                    border_color = color
                datasets.append(
                    ChartDataset(
                        label=ds.get("label", ""),
                        data=ds.get("data", []),
                        backgroundColor=bg_colors,
                        borderColor=border_color,
                    )
                )

            chart = ChartConfig(
                chartType=chart_type,
                title=chart_data.get("title", ""),
                labels=chart_data.get("labels", []),
                datasets=datasets,
                xLabel=chart_data.get("xLabel"),
                yLabel=chart_data.get("yLabel"),
            )

        return AssistantResponse(
            answer=raw.get("answer", ""),
            chart=chart,
            sql=raw.get("sql"),
        )
    except Exception as e:
        return AssistantResponse(answer=f"Error: {e}", chart=None, sql=None)

from pathlib import Path
from typing import Any, Callable, Dict

from .sdk import SkillROIClient


class CustomAgentAdapter:
    def __init__(self, jsonl_path: Path):
        self.client = SkillROIClient(jsonl_path)

    def run_task(
        self,
        task_id: str,
        task_type: str,
        task_summary: str,
        skill_name: str,
        skill_version: str,
        trigger_reason: str,
        input_summary: str,
        output_summary: str,
    ) -> str:
        run_id = self.client.start_run(task_id, task_type, task_summary)
        with self.client.track_skill(task_id, run_id, skill_name, skill_version, trigger_reason, input_summary) as inv:
            inv.set_output(output_summary, downstream_used=True, skill_success=True, cost_usd=0.01)
        self.client.end_run(run_id, task_id, task_success=True, total_cost_usd=0.01)
        return run_id


class LangChainToolAdapter:
    def __init__(self, jsonl_path: Path):
        self.client = SkillROIClient(jsonl_path)

    def invoke_tool(
        self,
        task_id: str,
        tool_name: str,
        tool_version: str,
        func: Callable[..., Any],
        tool_input: Dict[str, Any],
    ) -> Any:
        run_id = self.client.start_run(task_id, "langchain_tool", f"invoke {tool_name}")
        with self.client.track_skill(
            task_id,
            run_id,
            tool_name,
            tool_version,
            "langchain tool invocation",
            str(tool_input),
        ) as inv:
            result = func(**tool_input)
            inv.set_output(str(result), downstream_used=True, skill_success=True, cost_usd=0.01)
        self.client.end_run(run_id, task_id, task_success=True, total_cost_usd=0.01)
        return result


class OpenAIToolCallAdapter:
    def __init__(self, jsonl_path: Path):
        self.client = SkillROIClient(jsonl_path)

    def record_tool_call(self, task_id: str, tool_call: Dict[str, Any], result: Any) -> str:
        name = tool_call.get("name", "unknown_openai_tool")
        run_id = self.client.start_run(task_id, "openai_tool_call", f"tool call {name}")
        with self.client.track_skill(
            task_id,
            run_id,
            name,
            tool_call.get("version", "unknown"),
            "openai tool call",
            str(tool_call.get("arguments", {})),
        ) as inv:
            inv.set_output(str(result), downstream_used=True, skill_success=True, cost_usd=0.01)
        self.client.end_run(run_id, task_id, task_success=True, total_cost_usd=0.01)
        return run_id

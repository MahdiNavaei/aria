from __future__ import annotations

from typing import Callable

from scripts.engine.models import AttemptContext, ScenarioExecution, ScenarioSpec
from scripts.engine.scenarios.scenario01_desktop_doc import execute as execute_s01
from scripts.engine.scenarios.scenario02_digikala_fixture import execute as execute_s02
from scripts.engine.scenarios.scenario03_resume_upload import execute as execute_s03
from scripts.engine.scenarios.scenario04_hitl_mixed import execute as execute_s04
from scripts.engine.scenarios.scenario05_replay_failures import execute as execute_s05
from scripts.engine.scenarios.scenario06_teacher_stress import execute as execute_s06


ScenarioExecutor = Callable[[ScenarioSpec, AttemptContext], ScenarioExecution]

REGISTRY: dict[str, ScenarioExecutor] = {
    "scenario01_desktop_doc": execute_s01,
    "scenario02_digikala_fixture": execute_s02,
    "scenario03_resume_upload": execute_s03,
    "scenario04_hitl_mixed": execute_s04,
    "scenario05_replay_failures": execute_s05,
    "scenario06_teacher_stress": execute_s06,
}


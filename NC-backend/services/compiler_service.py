"""
Compiler Service — wraps CompilerGym interactions.

Provides a clean interface between route handlers and the CompilerGym API
so that routes never call CompilerGym directly.
"""

from __future__ import annotations

import os
import subprocess
import tempfile
from typing import Any, Dict, List

try:
    import compiler_gym
    from compiler_gym.datasets import Benchmark
except Exception:  # pragma: no cover - handled at runtime
    compiler_gym = None  # type: ignore[assignment]
    Benchmark = None  # type: ignore[misc,assignment]


def get_available_actions(env) -> List[str]:
    """
    Return the list of all available LLVM optimization pass flags
    from the environment's action space.
    """
    return list(env.action_space.flags)


def get_state(env) -> Dict[str, Any]:
    """
    Extract the current compiler state from the environment.

    Returns:
        dict with keys: instructions, ir_code
    """
    instructions = int(env.observation.IrInstructionCount())
    ir_code = str(env.observation.Ir())
    return {
        "instructions": instructions,
        "ir_code": ir_code,
    }


def apply_action(env, action_flag: str) -> Dict[str, Any]:
    """
    Apply a single optimization pass to the environment.

    Args:
        env: CompilerGym environment
        action_flag: LLVM pass flag string, e.g. "-inline"

    Returns:
        dict with: action, reward, instructions_before, instructions_after,
                   changed (bool)

    Raises:
        ValueError: if the action_flag is not in the action space.
    """
    # Resolve the flag to its numeric index
    try:
        action_index = env.action_space.flags.index(action_flag)
    except ValueError:
        raise ValueError(f"Unknown optimization pass: '{action_flag}'")

    instructions_before = int(env.observation.IrInstructionCount())

    # CompilerGym step returns (observation, reward, done, info)
    observation, reward, done, info = env.step(action_index)

    instructions_after = int(env.observation.IrInstructionCount())
    changed = instructions_before != instructions_after

    return {
        "action": action_flag,
        "reward": float(reward) if reward is not None else 0.0,
        "instructions_before": instructions_before,
        "instructions_after": instructions_after,
        "changed": changed,
    }


def load_benchmark(env, benchmark: str) -> Dict[str, Any]:
    """
    Reset the environment with a new benchmark program.

    Args:
        env: CompilerGym environment
        benchmark: benchmark URI, e.g. "cbench-v1/qsort"

    Returns:
        dict with: success, instructions
    """
    env.reset(benchmark=benchmark)
    instructions = int(env.observation.IrInstructionCount())
    return {
        "success": True,
        "instructions": instructions,
    }


def load_user_code(env, language: str, code: str) -> Dict[str, Any]:
    """
    Compile user-submitted source code to LLVM bitcode and load it into the
    CompilerGym LLVM environment.

    Implementation:
      1. Write source code to a temp file.
      2. Use system `clang` to compile to LLVM bitcode (`.bc`).
      3. Create a CompilerGym `Benchmark` from the bitcode bytes.
      4. `env.reset(benchmark=<Benchmark>)` to switch the active program.
    """
    if compiler_gym is None or Benchmark is None:
        raise RuntimeError(
            "compiler_gym is not installed. Install backend dependencies and "
            "run using Python 3.10 (CompilerGym requirement)."
        )

    language = (language or "").lower().strip()
    if language in {"c", "c99"}:
        clang_lang = "c"
        ext = "c"
    elif language in {"cpp", "c++", "cxx", "cc"}:
        clang_lang = "c++"
        ext = "cc"
    else:
        raise ValueError(f"Unsupported language '{language}'. Use 'c' or 'cpp'.")

    # Preferred path: use CompilerGym's LLVM toolchain via `make_benchmark()`
    # to avoid LLVM version mismatches (e.g., modern system clang emitting
    # bitcode that older LLVM cannot parse).
    try:
        from compiler_gym.envs.llvm.llvm_benchmark import make_benchmark

        with tempfile.TemporaryDirectory(prefix="neurocompiler_") as td:
            src_path = os.path.join(td, f"input.{ext}")
            with open(src_path, "w", encoding="utf-8") as f:
                f.write(code)

            benchmark = make_benchmark(
                src_path,
                # Mirrors the unoptimized-but-optimizable intent in CompilerGym.
                copt=[],
                system_includes=True,
            )

        env.reset(benchmark=benchmark)
        uri = str(benchmark.uri)
    except Exception:
        # Fallback: compile using system clang. This may fail if your clang
        # produces bitcode that is incompatible with the LLVM version used by
        # CompilerGym.
        clang = os.environ.get("CLANG", "clang")

        with tempfile.TemporaryDirectory(prefix="neurocompiler_") as td:
            src_path = os.path.join(td, f"input.{ext}")
            bc_path = os.path.join(td, "input.bc")

            with open(src_path, "w", encoding="utf-8") as f:
                f.write(code)

            cmd = [
                clang,
                "-x",
                clang_lang,
                "-O0",
                "-emit-llvm",
                "-c",
                src_path,
                "-o",
                bc_path,
            ]
            proc = subprocess.run(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
            if proc.returncode != 0:
                raise ValueError(
                    "clang failed to compile code to LLVM bitcode.\n"
                    f"command: {' '.join(cmd)}\n"
                    f"stderr: {proc.stderr.strip()}"
                )

            with open(bc_path, "rb") as f:
                bc_bytes = f.read()

        uri = f"benchmark://user-v0/custom-{len(code)}"
        benchmark = Benchmark.from_file_contents(uri=uri, data=bc_bytes)
        env.reset(benchmark=benchmark)

    instructions = int(env.observation.IrInstructionCount())
    return {
        "success": True,
        "benchmark": uri,
        "instructions": instructions,
    }

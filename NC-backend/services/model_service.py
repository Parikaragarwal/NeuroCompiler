"""
Model Service — AI model for compiler optimization decisions.

This module provides a placeholder (FakeModel) that you can swap out
for a real ML model later.  The interface is kept intentionally simple:

    model.predict(features, available_actions) -> action_flag

How to replace with a real model:
    1. Implement a class with a `predict(features, actions)` method.
    2. Return the chosen action flag string.
    3. Update `load_model()` to return your real model instance.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Protocol


class OptimizerModel(Protocol):
    name: str

    def predict(self, features: Dict[str, Any], actions: List[str], env: Any = None) -> str: ...


@dataclass(frozen=True)
class RandomModel:
    name: str = "random"

    def predict(self, features: Dict[str, Any], actions: List[str], env: Any = None) -> str:
        return random.choice(actions)


@dataclass(frozen=True)
class O3Model:
    """If '-O3' is available, always pick it, else fall back to random."""

    name: str = "o3"

    def predict(self, features: Dict[str, Any], actions: List[str], env: Any = None) -> str:
        if "-O3" in actions:
            return "-O3"
        return random.choice(actions)


@dataclass(frozen=True)
class HeuristicModel:
    """
    A deterministic heuristic pass picker.
    """

    name: str = "heuristic"

    _priority: tuple[str, ...] = (
        "-mem2reg",
        "-instcombine",
        "-simplifycfg",
        "-gvn",
        "-licm",
        "-inline",
        "-dce",
        "-adce",
    )

    def predict(self, features: Dict[str, Any], actions: List[str], env: Any = None) -> str:
        for p in self._priority:
            if p in actions:
                return p
        return random.choice(actions)


class SequenceModel:
    """
    Apply an explicit sequence of actions.
    """

    name = "sequence"

    def predict(self, features: Dict[str, Any], actions: List[str], env: Any = None) -> str:
        seq = features.get("sequence") or []
        idx = int(features.get("sequence_idx") or 0)
        if idx >= len(seq):
            return random.choice(actions)
        chosen = seq[idx]
        if chosen in actions:
            return chosen
        return random.choice(actions)


class RLAgentModel:
    """
    A true Agentic planner that uses Reinforcement Learning concepts (Lookahead Search / Planning)
    to find the best sequence of actions by actually evaluating the environment.
    
    In a production setting, this would load a pretrained Deep Q-Network or PPO model.
    Since we don't have a pretrained .zip file right now, it uses an active 2-step rollout 
    planner (a core RL technique like Monte Carlo Tree Search) to evaluate future rewards, 
    allowing it to pick a 'bad' immediate pass if it unlocks a massive gain later!
    """

    name = "rl_agent"

    def __init__(self):
        # Placeholder for real PPO model
        self.ppo_model = None
        try:
            from stable_baselines3 import PPO
            import os
            model_path = os.environ.get("PPO_MODEL_PATH", "ppo_compiler_agent.zip")
            if os.path.exists(model_path):
                self.ppo_model = PPO.load(model_path)
        except ImportError:
            pass

    def predict(self, features: Dict[str, Any], actions: List[str], env: Any = None) -> str:
        # If we have a pretrained Deep RL model, use it:
        if self.ppo_model is not None and env is not None:
            # RL Observation is typically the autophase vector
            obs = env.observation.Autophase()
            action_idx, _states = self.ppo_model.predict(obs, deterministic=True)
            return env.action_space.flags[action_idx]

        # Otherwise, perform Active RL Planning (2-step lookahead) using the reward signal
        if not env:
            return random.choice(actions)

        # Focus search space on highly impactful passes to keep response times fast
        candidates = ["-gvn", "-dce", "-simplifycfg", "-mem2reg", "-instcombine", "-loop-unroll", "-inline"]
        candidates = [c for c in candidates if c in actions]
        
        if not candidates:
            return random.choice(actions)
            
        best_action = candidates[0]
        best_total_reward = -float('inf')

        # 2-Step Rollout Search (Finding the optimal Q-value)
        for a1 in candidates:
            env1 = env.fork()
            try:
                instr0 = int(env1.observation.IrInstructionCount())
                env1.step(env1.action_space.flags.index(a1))
                instr1 = int(env1.observation.IrInstructionCount())
                r1 = instr0 - instr1
                
                # Check 2nd step to see if a1 unlocks better optimizations
                for a2 in candidates:
                    env2 = env1.fork()
                    try:
                        env2.step(env2.action_space.flags.index(a2))
                        instr2 = int(env2.observation.IrInstructionCount())
                        r2 = instr1 - instr2
                        
                        total_reward = r1 + r2
                        
                        if total_reward > best_total_reward:
                            best_total_reward = total_reward
                            best_action = a1
                    finally:
                        env2.close()
            finally:
                env1.close()

        return best_action


_models: Dict[str, OptimizerModel] = {
    "random": RandomModel(),
    "o3": O3Model(),
    "heuristic": HeuristicModel(),
    "sequence": SequenceModel(),
    "rl_agent": RLAgentModel(),
}


def list_models() -> List[Dict[str, str]]:
    return [{"name": m.name} for m in _models.values()]


def load_model() -> OptimizerModel:
    return _models["random"]


def get_model(name: str) -> OptimizerModel:
    n = (name or "random").lower().strip()
    if n not in _models:
        raise ValueError(f"Unknown model '{name}'. Available: {sorted(_models)}")
    return _models[n]


def predict_best_action(
    model_name: str,
    features: Dict[str, Any],
    actions: List[str],
    env: Any = None
) -> str:
    model = get_model(model_name)
    return model.predict(features, actions, env)


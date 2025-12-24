# src/engine/prompt_bridge.py
"""
PromptBridge: Cross-Model Prompt Transfer following the paper approach.

This implements the training-free framework from the PromptBridge paper that:
1. Uses MAP-RPE (Model-Adaptive Reflective Prompt Evolution) for calibration
2. Learns cross-model prompt mappings from alignment tasks
3. Enables zero-shot prompt adaptation to unseen tasks
"""

import json
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass
from ..models.base import BaseModelClient


@dataclass
class PromptPair:
    """A pair of calibrated prompts for source and target models."""
    task_name: str
    source_prompt: str
    target_prompt: str
    source_score: float
    target_score: float


@dataclass
class TransferMapping:
    """Learned transformation pattern from source to target model."""
    source_model: str
    target_model: str
    pattern_description: str  # High-level transformation rules
    prompt_pairs: List[PromptPair]  # Calibration examples


class MAP_RPE:
    """
    Model-Adaptive Reflective Prompt Evolution (MAP-RPE).
    
    Calibration method that uses:
    - Reflective feedback from an LLM
    - Metric-driven optimization (performance + behavioral scores)
    - Island-based population evolution for diversity
    """
    
    def __init__(
        self,
        reflection_model: BaseModelClient,
        target_model: BaseModelClient,
        max_iterations: int = 5,
        local_steps: int = 3,
        num_islands: int = 3
    ):
        """
        Initialize MAP-RPE calibrator.
        
        Args:
            reflection_model: Model used for reflective prompt refinement (e.g., GPT-4)
            target_model: Model being calibrated for
            max_iterations: Global iteration count
            local_steps: Local evolution steps per calibration question
            num_islands: Number of prompt islands for diversity
        """
        self.reflection_model = reflection_model
        self.target_model = target_model
        self.max_iterations = max_iterations
        self.local_steps = local_steps
        self.num_islands = num_islands
        
    def evolve_prompt(
        self,
        initial_prompt: str,
        task_examples: List[Dict],
        evaluation_fn: callable
    ) -> Tuple[str, float]:
        """
        Evolve a prompt using reflective optimization.
        
        Args:
            initial_prompt: Starting prompt template
            task_examples: List of task examples for calibration
            evaluation_fn: Function to score prompt performance
            
        Returns:
            Tuple of (optimized_prompt, best_score)
        """
        # Island-based prompt database
        islands = {i: [] for i in range(self.num_islands)}
        best_prompt = initial_prompt
        best_score = 0.0
        
        # Initialize islands with initial prompt
        for island_id in range(self.num_islands):
            islands[island_id].append({
                'prompt': initial_prompt,
                'score': 0.0,
                'generation': 0
            })
        
        # Global evolution loop
        for iteration in range(self.max_iterations):
            print(f"  MAP-RPE Iteration {iteration + 1}/{self.max_iterations}")
            
            # Evaluate current best on examples
            for example in task_examples[:5]:  # Use subset for efficiency
                # Local evolution within islands
                for local_step in range(self.local_steps):
                    # Select parent from random island
                    island_id = iteration % self.num_islands
                    parent = max(islands[island_id], key=lambda x: x['score'])
                    
                    # Reflective prompt generation
                    reflection_prompt = self._build_reflection_query(
                        task_description="Blog QA extraction",
                        current_prompt=parent['prompt'],
                        example=example,
                        feedback=f"Current score: {parent['score']:.2f}"
                    )
                    
                    # Generate child prompt via reflection
                    child_resp = self.reflection_model.generate(reflection_prompt)
                    child_prompt = self._extract_prompt(child_resp['output'])
                    
                    # Validate the prompt is usable (has {input} and can be formatted)
                    try:
                        # Test if prompt can be formatted
                        test_format = child_prompt.format(input="test")
                        prompt_is_valid = True
                    except (KeyError, ValueError) as e:
                        print(f"    ⚠ Generated prompt has formatting issue: {e}")
                        print(f"    Using parent prompt instead")
                        child_prompt = parent['prompt']  # Fall back to parent
                        prompt_is_valid = False
                    
                    # Evaluate child prompt
                    child_score = evaluation_fn(child_prompt, [example])
                    
                    # Add to island
                    islands[island_id].append({
                        'prompt': child_prompt,
                        'score': child_score,
                        'generation': iteration
                    })
                    
                    # Update global best
                    if child_score > best_score:
                        best_prompt = child_prompt
                        best_score = child_score
            
            # Island migration: share top prompts between islands
            if iteration % 2 == 0 and iteration > 0:
                self._migrate_between_islands(islands)
        
        return best_prompt, best_score
    
    def _build_reflection_query(
        self,
        task_description: str,
        current_prompt: str,
        example,  # EvalExample object
        feedback: str
    ) -> str:
        """Build reflective query for prompt evolution."""
        # Handle both EvalExample objects and dict for compatibility
        input_text = example.input_text if hasattr(example, 'input_text') else example.get('input_text', '')
        
        return f"""You are an expert prompt engineer. Your task is to improve the following prompt for {task_description}.

CURRENT PROMPT:
{current_prompt}

EXAMPLE INPUT:
{input_text[:500]}...

PERFORMANCE FEEDBACK:
{feedback}

Your goal: Analyze the current prompt's weaknesses and generate an IMPROVED version that will work better with the target model. Focus on:
1. Clarity and specificity
2. Output format instructions
3. Edge case handling
4. Model-specific optimization

IMPORTANT: Your improved prompt MUST include the {{input}} placeholder exactly as shown. This is a template variable that will be filled at runtime.

Return ONLY the improved prompt text, no explanations or additional commentary."""
    
    def _extract_prompt(self, response: str) -> str:
        """Extract prompt from reflection model's response."""
        # Remove markdown code blocks if present
        if "```" in response:
            lines = response.split('\n')
            in_block = False
            prompt_lines = []
            for line in lines:
                if line.strip().startswith('```'):
                    in_block = not in_block
                    continue
                if in_block or not line.strip().startswith('```'):
                    prompt_lines.append(line)
            extracted = '\n'.join(prompt_lines).strip()
        else:
            extracted = response.strip()
        
        # Escape any stray braces that aren't {input}
        # Replace all {...} patterns except {input} with {{...}}
        import re
        # Find all {...} patterns that are NOT {input}
        def escape_braces(match):
            content = match.group(1)
            if content == 'input':
                return '{input}'  # Keep {input} as is
            else:
                return '{{' + content + '}}'  # Escape other braces
        
        extracted = re.sub(r'\{([^}]+)\}', escape_braces, extracted)
        
        # Validate that the prompt has a {input} placeholder
        # If it doesn't have it, add it
        if '{input}' not in extracted:
            # Add a basic template structure if missing
            extracted = extracted + "\n\nBLOG:\n{input}\n"
        
        return extracted
    
    def _migrate_between_islands(self, islands: Dict):
        """Share top-performing prompts between islands for diversity."""
        all_prompts = []
        for island_id, island in islands.items():
            # Get top 2 from each island
            top = sorted(island, key=lambda x: x['score'], reverse=True)[:2]
            all_prompts.extend(top)
        
        # Redistribute to islands
        for idx, prompt_data in enumerate(all_prompts):
            target_island = idx % len(islands)
            if prompt_data not in islands[target_island]:
                islands[target_island].append(prompt_data)


class PromptBridge:
    """
    Cross-Model Prompt Transfer Framework.
    
    Implements the PromptBridge approach:
    1. Calibration: Use MAP-RPE to get optimal prompts for both models
    2. Mapping Extraction: Learn transformation patterns from prompt pairs
    3. Adaptation: Apply learned mapping to unseen tasks
    """
    
    def __init__(
        self,
        source_model: BaseModelClient,
        target_model: BaseModelClient,
        mapping_extractor: BaseModelClient,  # High-capability LLM (e.g., GPT-4)
        adapter_model: BaseModelClient,       # Model for applying mappings
    ):
        """
        Initialize PromptBridge framework.
        
        Args:
            source_model: Original model prompts were designed for
            target_model: New model to migrate to
            mapping_extractor: LLM to learn transformation patterns
            adapter_model: LLM to apply transformations to new tasks
        """
        self.source_model = source_model
        self.target_model = target_model
        self.mapping_extractor = mapping_extractor
        self.adapter_model = adapter_model
        self.transfer_mapping: Optional[TransferMapping] = None
    
    def calibrate(
        self,
        alignment_tasks: List[Dict],
        initial_prompt: str,
        evaluation_fn: callable
    ) -> TransferMapping:
        """
        Phase 1: Calibration on alignment tasks.
        
        Uses MAP-RPE to find optimal prompts for source and target models
        on a set of alignment tasks.
        
        Args:
            alignment_tasks: List of tasks to calibrate on
            initial_prompt: Starting prompt template
            evaluation_fn: Function to evaluate prompt quality
            
        Returns:
            TransferMapping with learned transformation patterns
        """
        print(f"\n{'='*60}")
        print("CALIBRATION PHASE: Finding optimal prompts")
        print(f"{'='*60}")
        
        prompt_pairs = []
        
        for i, task in enumerate(alignment_tasks, 1):
            print(f"\n[{i}/{len(alignment_tasks)}] Calibrating on: {task['name']}")
            
            # Evolve prompt for source model
            print(f"  ├─ Optimizing for source model ({self.source_model.name})...")
            source_evolver = MAP_RPE(
                reflection_model=self.mapping_extractor,
                target_model=self.source_model,
                max_iterations=2,  # Reduced from 3 for faster execution
                local_steps=1       # Reduced from 2 for faster execution
            )
            source_prompt, source_score = source_evolver.evolve_prompt(
                initial_prompt=initial_prompt,
                task_examples=task['examples'],
                evaluation_fn=lambda p, ex: evaluation_fn(self.source_model, p, ex)
            )
            print(f"  │  Score: {source_score:.3f}")
            
            # Evolve prompt for target model
            print(f"  ├─ Optimizing for target model ({self.target_model.name})...")
            target_evolver = MAP_RPE(
                reflection_model=self.mapping_extractor,
                target_model=self.target_model,
                max_iterations=2,  # Reduced from 3 for faster execution
                local_steps=1       # Reduced from 2 for faster execution
            )
            target_prompt, target_score = target_evolver.evolve_prompt(
                initial_prompt=initial_prompt,
                task_examples=task['examples'],
                evaluation_fn=lambda p, ex: evaluation_fn(self.target_model, p, ex)
            )
            print(f"  └─ Score: {target_score:.3f}")
            
            # Store calibrated pair
            prompt_pairs.append(PromptPair(
                task_name=task['name'],
                source_prompt=source_prompt,
                target_prompt=target_prompt,
                source_score=source_score,
                target_score=target_score
            ))
        
        # Extract transformation mapping
        print(f"\n{'='*60}")
        print("MAPPING EXTRACTION: Learning transformation patterns")
        print(f"{'='*60}")
        
        pattern_description = self._extract_mapping(prompt_pairs)
        
        self.transfer_mapping = TransferMapping(
            source_model=self.source_model.name,
            target_model=self.target_model.name,
            pattern_description=pattern_description,
            prompt_pairs=prompt_pairs
        )
        
        print(f"\n✓ Calibration complete!")
        print(f"  Learned transformation pattern for:")
        print(f"  {self.source_model.name} → {self.target_model.name}")
        
        return self.transfer_mapping
    
    def _extract_mapping(self, prompt_pairs: List[PromptPair]) -> str:
        """
        Extract transferable transformation pattern from prompt pairs.
        
        Uses the mapping extractor LLM to analyze differences between
        source and target prompts and summarize the transformation rules.
        """
        # Build analysis prompt
        pairs_text = "\n\n".join([
            f"TASK: {pair.task_name}\n"
            f"SOURCE PROMPT:\n{pair.source_prompt}\n\n"
            f"TARGET PROMPT:\n{pair.target_prompt}"
            for pair in prompt_pairs[:5]  # Use subset for token efficiency
        ])
        
        extraction_prompt = f"""You are analyzing how prompts should be transformed when migrating from {self.source_model.name} to {self.target_model.name}.

Below are pairs of optimized prompts for the same tasks on different models:

{pairs_text}

Analyze these pairs and identify the consistent transformation patterns. What changes are systematically applied when converting a {self.source_model.name} prompt to a {self.target_model.name} prompt?

Focus on:
1. Structural changes (formatting, sections, organization)
2. Instruction style differences
3. Specificity and detail level
4. Output format requirements
5. Model-specific features or keywords

Provide a concise summary of the transformation rules (max 500 words).

TRANSFORMATION PATTERN:"""
        
        response = self.mapping_extractor.generate(extraction_prompt)
        return response['output']
    
    def adapt_prompt(self, source_prompt: str) -> str:
        """
        Phase 2: Test-time adaptation for unseen tasks.
        
        Apply learned transformation mapping to adapt a source prompt
        for the target model without additional calibration.
        
        Args:
            source_prompt: Prompt optimized for source model
            
        Returns:
            Adapted prompt for target model
        """
        if not self.transfer_mapping:
            raise ValueError("Must call calibrate() before adapt_prompt()")
        
        # Build adaptation prompt
        adaptation_prompt = f"""You are a prompt migration expert. You need to adapt a prompt from {self.source_model.name} to {self.target_model.name}.

LEARNED TRANSFORMATION PATTERN:
{self.transfer_mapping.pattern_description}

EXAMPLE TRANSFORMATIONS:
{self._format_example_pairs(self.transfer_mapping.prompt_pairs[:3])}

Now apply this pattern to transform the following {self.source_model.name} prompt into a {self.target_model.name} prompt:

SOURCE PROMPT:
{source_prompt}

Return ONLY the adapted prompt for {self.target_model.name}, no explanations.

ADAPTED PROMPT:"""
        
        response = self.adapter_model.generate(adaptation_prompt)
        adapted_prompt = response['output']
        
        # Clean up
        if "```" in adapted_prompt:
            adapted_prompt = self._extract_prompt(adapted_prompt)
        
        return adapted_prompt
    
    def _format_example_pairs(self, pairs: List[PromptPair]) -> str:
        """Format example prompt pairs for in-context learning."""
        examples = []
        for i, pair in enumerate(pairs, 1):
            examples.append(
                f"Example {i} ({pair.task_name}):\n"
                f"SOURCE: {pair.source_prompt[:200]}...\n"
                f"TARGET: {pair.target_prompt[:200]}..."
            )
        return "\n\n".join(examples)
    
    def _extract_prompt(self, response: str) -> str:
        """Extract prompt from adapter model's response."""
        if "```" in response:
            lines = response.split('\n')
            in_block = False
            prompt_lines = []
            for line in lines:
                if line.strip().startswith('```'):
                    in_block = not in_block
                    continue
                if in_block or not line.strip().startswith('```'):
                    prompt_lines.append(line)
            return '\n'.join(prompt_lines).strip()
        return response.strip()
    
    def save_mapping(self, filepath: str):
        """Save learned mapping to disk."""
        if not self.transfer_mapping:
            raise ValueError("No mapping to save")
        
        data = {
            'source_model': self.transfer_mapping.source_model,
            'target_model': self.transfer_mapping.target_model,
            'pattern': self.transfer_mapping.pattern_description,
            'pairs': [
                {
                    'task': p.task_name,
                    'source_prompt': p.source_prompt,
                    'target_prompt': p.target_prompt,
                    'source_score': p.source_score,
                    'target_score': p.target_score
                }
                for p in self.transfer_mapping.prompt_pairs
            ]
        }
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    
    def load_mapping(self, filepath: str):
        """Load learned mapping from disk."""
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        pairs = [
            PromptPair(
                task_name=p['task'],
                source_prompt=p['source_prompt'],
                target_prompt=p['target_prompt'],
                source_score=p['source_score'],
                target_score=p['target_score']
            )
            for p in data['pairs']
        ]
        
        self.transfer_mapping = TransferMapping(
            source_model=data['source_model'],
            target_model=data['target_model'],
            pattern_description=data['pattern'],
            prompt_pairs=pairs
        )

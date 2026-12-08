"""Lazy-loaded text generation adapter with a safe CPU/GPU switch."""
import logging
import torch
from transformers import pipeline, set_seed


class LargeLanguageModel:
    def __init__(self, model_name="gpt2", use_cuda=False, seed=42):
        self.model_name = model_name
        # Keep the preference separate from the method name; the old boolean
        # attribute shadowed use_cuda() and made GPU switching impossible.
        self.use_gpu = bool(use_cuda)
        self.seed = seed
        self.generator = None

    def _set_generator(self):
        try:
            set_seed(self.seed)
            device = 0 if self.use_gpu and torch.cuda.is_available() else -1
            self.generator = pipeline(
                "text-generation", model=self.model_name, device=device
            )
            logging.info("Модель '%s' загружена (device=%s).", self.model_name, device)
            return self.generator
        except Exception:
            logging.exception("Не удалось загрузить модель '%s'.", self.model_name)
            self.generator = None
            raise

    def use_cuda(self):
        """Select CUDA when available; load the model on the next generation."""
        self.use_gpu = True
        self.generator = None

    def use_cpu(self):
        """Select CPU; load the model on the next generation."""
        self.use_gpu = False
        self.generator = None

    def generate_text(self, prompt, max_length=100):
        try:
            if self.generator is None:
                self._set_generator()
            output = self.generator(
                prompt,
                max_new_tokens=max(1, int(max_length)),
                num_return_sequences=1,
                do_sample=True,
            )[0]["generated_text"]
            return output
        except Exception as exc:
            logging.exception("Ошибка при генерации текста.")
            return f"Генерация недоступна: {exc}"

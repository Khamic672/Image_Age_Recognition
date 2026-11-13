from dataclasses import dataclass
import numpy as np


@dataclass
class Mesh:
    landmarks: np.ndarray
    transform: np.ndarray


class FaceInputError(ValueError):
    def __init__(self, reason: str, message: str):
        super().__init__(message)
        self.reason = reason

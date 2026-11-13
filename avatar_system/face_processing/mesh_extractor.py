from threading import Lock
import numpy as np
import mediapipe as mp
from avatar_system.schemas.face_schema import Mesh


class MeshExtractor:
    def __init__(self, model_path):
        options = mp.tasks.vision.FaceLandmarkerOptions(
            base_options=mp.tasks.BaseOptions(model_asset_path=str(model_path)),
            running_mode=mp.tasks.vision.RunningMode.IMAGE,
            num_faces=2,
            min_face_detection_confidence=0.6,
            min_face_presence_confidence=0.6,
            output_facial_transformation_matrixes=True,
        )
        self.model = mp.tasks.vision.FaceLandmarker.create_from_options(options)
        self.lock = Lock()

    def extract_mesh(self, image) -> list[Mesh]:
        with self.lock:
            result = self.model.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=image))
        return [Mesh(np.array([[p.x, p.y, p.z] for p in landmarks]), np.asarray(matrix))
                for landmarks, matrix in zip(result.face_landmarks,
                                              result.facial_transformation_matrixes)]

    def close(self):
        self.model.close()

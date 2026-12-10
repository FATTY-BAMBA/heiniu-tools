# Face landmarks model

`face_detection_yunet_2023mar.onnx` (≈230 KB, stored as plain-text base64 parts, decoded to ~/.cache/heiniu on first use) — YuNet face detector with 5 landmarks, from
[opencv/opencv_zoo](https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet), MIT licence.

Bundled so captions can be placed off the mouth and eyes without any download. If OpenCV can't load it,
the renderer keeps every caption at its style's default height and the render continues.

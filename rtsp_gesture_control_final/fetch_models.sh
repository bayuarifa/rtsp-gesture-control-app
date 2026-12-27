#!/bin/sh
set -eu
mkdir -p models
fetch() { curl -fSsL --retry 3 --connect-timeout 15 --max-time 180 -o "$1" "$2"; }
fetch models/gesture.task https://storage.googleapis.com/mediapipe-models/gesture_recognizer/gesture_recognizer/float16/1/gesture_recognizer.task
model() {
    if ! fetch "$1" "https://media.githubusercontent.com/media/opencv/opencv_zoo/main/models/$2" || [ "$(wc -c < "$1")" -lt 10000 ]; then
        fetch "$1" "https://huggingface.co/opencv/opencv_zoo/resolve/main/models/$2"
    fi
    test "$(wc -c < "$1")" -ge 10000
}
model models/yunet.onnx face_detection_yunet/face_detection_yunet_2023mar.onnx
model models/sface.onnx face_recognition_sface/face_recognition_sface_2021dec.onnx

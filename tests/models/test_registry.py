from scripts.common import config


def test_one_checkpoint_format_per_selected_variant():
    for entry in config("models")["models"]:
        names = [file["name"] for file in entry["files"]]
        if entry["format"] == "safetensors" and entry["priority"] != "optional":
            assert len([name for name in names if name.endswith(".safetensors")]) == 1
            assert "pytorch_model.bin" not in names
        if entry["format"] == "GGUF":
            assert len([name for name in names if name.endswith(".gguf")]) == 1

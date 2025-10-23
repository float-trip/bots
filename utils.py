import subprocess


def is_gpu_available():
    try:
        nvidia_smi_output = subprocess.check_output(
            [
                "nvidia-smi",
                "--query-gpu=memory.used",
                "--format=csv,noheader,nounits",
            ],
            text=True,
        )

        memory_usage = int(nvidia_smi_output.strip().split("\n")[0])
        return memory_usage < 1000
    except Exception as e:
        print(f"Error: {e}")
        return False

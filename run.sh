#!/bin/bash

# Path to the lock file
LOCKFILE="/CHANGE_ME/logs/bots.lock"

# Check if the lock file exists
if [ -f "$LOCKFILE" ]; then
    echo "The script is already running."
    exit 1
fi

# Create a lock file to indicate the script is running
touch "$LOCKFILE"

# Ensure the lock file is removed when the script exits
trap "rm -f $LOCKFILE; exit" SIGHUP SIGINT SIGTERM EXIT

# Check GPU memory usage
GPU_MEM_USAGE=$(/usr/lib/wsl/lib/nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | awk '{print $1}')

# Exit if GPU memory usage is greater than or equal to 1500MB
if [ "$GPU_MEM_USAGE" -ge 1500 ]; then
    echo "GPU memory usage is greater than or equal to 1500MB."
    rm -f "$LOCKFILE"
    exit 1
fi


source /CHANGE_ME/miniconda/etc/profile.d/conda.sh
conda activate env
cd /m/drama || exit
python -m bots bb
sleep 5
python -m bots mg rdrama
sleep 5
python -m bots mg wpd

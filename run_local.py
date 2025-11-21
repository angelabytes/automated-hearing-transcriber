import os
import sys
import subprocess
import shutil
import platform

def get_venv_python():
    """Returns the path to the python executable inside the venv."""
    venv_dir = os.path.join(os.getcwd(), ".venv")
    if platform.system() == "Windows":
        return os.path.join(venv_dir, "Scripts", "python.exe")
    return os.path.join(venv_dir, "bin", "python")

def get_venv_site_packages():
    """Returns the path to site-packages inside the venv."""
    venv_dir = os.path.join(os.getcwd(), "venv")
    if platform.system() == "Windows":
        return os.path.join(venv_dir, "Lib", "site-packages")
    
    # For Linux/Mac, find the pythonX.Y folder
    lib_dir = os.path.join(venv_dir, "lib")
    if os.path.exists(lib_dir):
        for item in os.listdir(lib_dir):
            if item.startswith("python"):
                return os.path.join(lib_dir, item, "site-packages")
    return None

def main():
    print("--- SETTING UP LOCAL ENVIRONMENT ---")

    # 1. Check for FFmpeg
    if not shutil.which("ffmpeg"):
        print("Error: FFmpeg is not installed or not in your PATH.")
        print("  - Mac: brew install ffmpeg")
        print("  - Linux: sudo apt install ffmpeg")
        print("  - Windows: Download from ffmpeg.org and add to PATH")
        sys.exit(1)

    # 2. Create Virtual Environment if missing
    if not os.path.exists("venv"):
        print("Creating virtual environment...")
        subprocess.check_call([sys.executable, "-m", "venv", "venv"])

    venv_python = get_venv_python()

    # 3. Install Dependencies
    print("Installing/Updating dependencies...")
    subprocess.check_call([venv_python, "-m", "pip", "install", "-r", "requirements.txt"])

    # 4. Prepare Environment Variables (Fix for NVIDIA Library Loading on Linux)
    env = os.environ.copy()
    site_packages = get_venv_site_packages()
    
    # On Linux, we must add the pip-installed nvidia libs to LD_LIBRARY_PATH
    # This block is skipped on Windows/Mac
    if site_packages and platform.system() == "Linux":
        nvidia_paths = [
            os.path.join(site_packages, "nvidia", "cudnn", "lib"),
            os.path.join(site_packages, "nvidia", "cublas", "lib")
        ]
        # Only add existing paths
        valid_paths = [p for p in nvidia_paths if os.path.exists(p)]
        
        if valid_paths:
            current_ld = env.get("LD_LIBRARY_PATH", "")
            new_ld = ":".join(valid_paths + [current_ld]) if current_ld else ":".join(valid_paths)
            env["LD_LIBRARY_PATH"] = new_ld
            print(f"-> Updated LD_LIBRARY_PATH to include local NVIDIA libs")

    # 5. Determine Script to Run
    script_to_run = "main.py"
    script_args = sys.argv[1:]

    if "--manual" in sys.argv:
        script_to_run = "manual_test.py"
        script_args = [arg for arg in sys.argv[1:] if arg != "--manual"]
        print(f"\n-> MODE: Manual Testing ({script_to_run})")
    else:
        print(f"\n-> MODE: Automated Channel Scan ({script_to_run})")

    print("--- STARTING APPLICATION ---")
    
    cmd = [venv_python, script_to_run] + script_args
    
    try:
        # IMPORTANT: Pass the modified env with LD_LIBRARY_PATH
        subprocess.check_call(cmd, env=env)
    except subprocess.CalledProcessError as e:
        print(f"\nApplication exited with error code {e.returncode}")
    except KeyboardInterrupt:
        print("\nStopped by user.")

    print("--- DONE ---")

if __name__ == "__main__":
    main()
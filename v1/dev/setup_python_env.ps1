# Set the path to the directory containing your Python scripts and where the venv will be created
$scriptDir = "g:\My Drive\huusen\generated\"
Set-Location -LiteralPath $scriptDir

# Define the virtual environment path
$venvPath = Join-Path $scriptDir "venv"

# Check if the virtual environment already exists
if (-not (Test-Path $venvPath)) {
    Write-Host "Creating virtual environment at $venvPath..."
    python -m venv $venvPath
    Write-Host "Virtual environment created."
} else {
    Write-Host "Virtual environment already exists at $venvPath."
}

# Activate the virtual environment
Write-Host "Activating virtual environment..."
# Check for Windows-style activation script
$activateScript = Join-Path $venvPath "Scripts\Activate.ps1"
if (Test-Path $activateScript) {
    . $activateScript
    Write-Host "Virtual environment activated."
} else {
    Write-Warning "Activation script not found at $activateScript. Please activate manually if needed."
}

# --- Instructions for running your Python scripts ---
Write-Host "`nTo run your Python scripts, ensure the virtual environment is activated."
Write-Host "If it's not already active (indicated by '(venv)' in your prompt), run:"
Write-Host "    . $activateScript"
Write-Host "`nThen you can run your Python scripts like this:"
Write-Host "    python .\colab_codegen_for_win_pyinstaller.py"
Write-Host "    python .\invisible_voice_memo.py"
Write-Host "`nIf your scripts require specific Python packages (e.g., pyinstaller), install them using pip:"
Write-Host "    pip install pyinstaller"
Write-Host "`nRemember to deactivate the environment when you're done:"
Write-Host "    deactivate"

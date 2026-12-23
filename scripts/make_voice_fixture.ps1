# Synthetic non-patient English fixture for the development-only browser harness.
Add-Type -AssemblyName System.Speech
$fixturePath = Join-Path $PSScriptRoot '..\frontend\tests\synthetic-voice.wav'
$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer
$format = New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo(16000, [System.Speech.AudioFormat.AudioBitsPerSample]::Sixteen, [System.Speech.AudioFormat.AudioChannel]::Mono)
try {
    $synth.SetOutputToWaveFile($fixturePath, $format)
    $synth.Speak('I have swelling. I have redness. For three days. I do not have fever.')
} finally { $synth.Dispose() }
Write-Output 'Synthetic voice fixture created for local QA; no microphone was accessed.'

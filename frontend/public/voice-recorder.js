// Audio stays in memory. No connection to the speakers; output is silence.
class VoiceRecorder extends AudioWorkletProcessor {
  process(inputs) {
    const channel = inputs[0]?.[0];
    if (channel) this.port.postMessage(channel.slice());
    return true;
  }
}
registerProcessor("voice-recorder", VoiceRecorder);

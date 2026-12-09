import time

from voice_new import speak, finish

start = time.time()


def stamp(label):
    print(f"{label} at {time.time() - start:.2f} s")


speak("Hello Marwan! I am Anna. It is lovely to see you!")
stamp("greeting returned")

sentences = [
    "This is the new voice module.",
    "It keeps one player open, so my sentences should flow together.",
    "Tell me if you hear any gaps between these sentences.",
]
for number, sentence in enumerate(sentences, start=1):
    speak(sentence)
    stamp(f"sentence {number} returned")

print("Waiting 30 seconds in silence...")
time.sleep(30)

speak("I am back after a long silence. Can you still hear me?")
stamp("last sentence returned")

finish()
stamp("finished")

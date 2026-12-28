import speech_recognition as sr

recognizer = sr.Recognizer()

try:
    with sr.Microphone(device_index=1) as source:
        print("Microphone ready!")
        print("Please speak something...")

        recognizer.adjust_for_ambient_noise(source, duration=1)
        audio = recognizer.listen(
            source,
            timeout=10,
            phrase_time_limit=20
        )

    print("Converting voice to text...")

    text = recognizer.recognize_google(
        audio,
        language="en-US"
    )

    print("You said:", text)

except sr.WaitTimeoutError:
    print("No voice detected. Please try again.")

except sr.UnknownValueError:
    print("Sorry, I could not understand your voice.")

except sr.RequestError as e:
    print("Speech recognition service error:", e)

except Exception as e:
    print("Error:", e)
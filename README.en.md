# Comparsa

Voice translator for ROB RUN. Comparsa listens to what other players say, translates it and shows the text in a window. It also suggests short replies, with how to pronounce them, for you to say in your own voice.

Made by @luucasviana. Supported by Yowpi Tech.

<!-- só no TXT
For news and updates, follow @luucasviana on X: x.com/luucasviana
fim -->
<!-- só no GitHub -->
For news and updates, [follow @luucasviana on X](https://x.com/intent/follow?screen_name=luucasviana).

[Português](README.md) · **English** · [Español](README.es.md)

![Comparsa translating a line and suggesting replies](codigo-aberto/instalador/imagens/painel-en.png)
<!-- fim -->

## What you need

- 64-bit Windows 11. It should work on Windows 10, but we haven't tested it yet.
- Internet and 1 GB of free disk space.
- A free Google key, which you get in step 2.

## 1. Install

<!-- só no GitHub -->
1. Click [**Comparsa.zip**](https://github.com/luucasviana/comparsa-robrun/releases/latest/download/Comparsa.zip) to download it. If your browser warns that the file isn't commonly downloaded, choose to keep it.
   <!-- fim -->
1. Close the game.
1. Right-click **Comparsa.zip** and choose **Extract All**.
1. In the folder that opens, double-click **Comparsa-Setup.exe**.
1. If you see "Windows protected your PC", click **More info** and then **Run anyway**. Windows shows this because the program is new and has no paid digital signature.
1. Choose your language, read and accept the terms, pick your shortcuts and click **Install**.
1. At the end, click **Finish**. Comparsa opens by itself.

The first time, it downloads the part that recognizes speech (464 MB). Keep the window open until it's done. While it downloads, go to step 2.

## 2. Get your free Google key

The key turns on the artificial intelligence that translates. Comparsa's first screen already asks for it.
<!-- só no GitHub -->
![The screen that asks for the key, with the three steps](codigo-aberto/instalador/imagens/chave-en.png)

<!-- fim -->

1. Open aistudio.google.com/apikey. The **Open** button on the first screen takes you there.
1. Sign in with your Google account and accept the terms.
1. Copy the key, which should already be there. If there isn't one, click **Create API key**.
1. Paste the key into Comparsa and click **Connect**. A new key can take up to a minute to start working.

Before you use it, know that:

- Google requires you to be 18. On the free plan, it may read transcripts to improve its products.
- The key is yours alone. Don't send it to anyone and don't show it on stream.
- A Claude or GPT key works too. Paste it the same way and Comparsa recognizes it. Those two are paid.
- Without a key, you can still use the quick phrases and read what people say, untranslated.

## 3. Choose your tone

On the second screen, pick one of the three tones and click **Continue**. The tone is your persona: how the suggested replies speak for you. Three come ready: Friendly, Playful and Direct. Step 6 shows how to create your own.

## 4. Test the sound

On the third screen, click **Play test line**. The bars move and the translation shows up. If the bars don't move, the sound is coming out of another device: choose the right headset in the Windows sound settings.

Then click **All set, let's play**. The translator stays on.

## 5. Use it in the game

- What the others say shows up translated, in big letters. Next to it or below it are the suggestions: click one and read it out loud, just as it's written.
- Want to say something else? Write it in English, click **Translate** and read it.
- Next time, open Comparsa and click **Turn on translator**. Ctrl + Alt + X also turns it on and off, even with the game in front.
- With two monitors, the window opens on the second one. With only one, use Alt + Tab to go from the game to Comparsa.
- Under the gear (**Settings**), you can change your language and their language.
- To quit, close the window with the X. The whole program closes.

## 6. Create your persona

1. Click the gear (**Settings**) at the top of the window. On the **Tones** line, click **Edit**.
1. Click **New tone**.
1. Give it a name and say how you talk in this tone.
1. Click **Save**.

<!-- só no GitHub -->
![The tones screen, with the name and how you talk filled in](codigo-aberto/instalador/imagens/tom-en.png)

<!-- fim -->
The more concrete you are, the better the replies. An example:

> I play solo and I'm easygoing. I don't talk much, I'm polite, and I make it clear I don't want a fight. If someone asks for help, I help.

Saving only stores the tone. To use it, go back to the main screen, click the tone's name, above the suggestions, and pick the new one. That's also how you switch tones during the game.

## If something goes wrong

- **No sound is coming from your PC.** The game is playing through another device. Click **Open sound settings** and choose the headset you use.
- **Today's free limit is used up.** Google resets it the next day. The screen shows the time, and translation comes back by itself.
- **I couldn't get the listening part ready.** Check your internet and disk space. Then click **Try again**.
- **Smart App Control blocked the installer.** This Windows 11 protection doesn't open programs without a digital signature, so you can't install Comparsa on that PC yet. Don't turn the protection off just for Comparsa.
<!-- só no GitHub -->
- **Something else.** Press Windows + R, paste `%USERPROFILE%\.tradutor-voz` and press Enter. Open an [issue](https://github.com/luucasviana/comparsa-robrun/issues) and attach the file `registro.txt`. It only keeps errors, never what people said, but it may show your Windows user name.
<!-- fim -->
<!-- só no TXT
- Something else: press Windows + R, paste %USERPROFILE%\.tradutor-voz and press Enter. Send the file registro.txt to whoever gave you the program. It only keeps errors, never what people said.
fim -->

## What Comparsa does and doesn't do

- From the game, it only hears the sound that comes out of your PC. It doesn't use your microphone and doesn't touch anything in the game.
- Speech becomes text on your own PC. The sound is never recorded or sent.
- Only text goes to the service your key belongs to: what people say, what you write, the replies you choose and your tone. While it's on, it hears everything your PC plays: speech in another language from a Discord call or a video goes too.
- Your key stays encrypted on your PC.
- When it opens, it checks GitHub for a new version. If there is one, the **Update** button shows up at the top of the window. Only when you click it and confirm does it download the new version, close, install it and open again. Your key and your preferences stay.

## What about Kefir?

Comparsa is a fan project, not affiliated with Kefir, the company behind ROB RUN. While building the first version, we sent Kefir an email explaining that the program doesn't modify the game and only helps with language. They have been informed and haven't replied yet. We're waiting for their reply to make it official, so the community can use it with their support.

## Uninstall

Open Windows **Settings**, go to **Apps** and then **Installed apps**. Find Comparsa, click the three dots, then **Uninstall**, and confirm. It asks if you also want to delete your key, your preferences and the part that recognizes speech.

<!-- só no GitHub -->
## For developers

The code is in the [codigo-aberto](codigo-aberto) folder. The [instalador](instalador) folder holds the same Comparsa.zip from step 1.

- **Run from source:** install Python 3.12 and open `codigo-aberto\iniciar.bat`. It creates a Python environment in `%USERPROFILE%\.tradutor-voz\venv`.
- **Test:** in the `codigo-aberto` folder, with the Python from that environment, run `python -m unittest`.
- **Build the installer:** in the same folder and with the same Python, run `python instalador/montar.py WORK_FOLDER OUTPUT_FOLDER`. It needs Inno Setup 7.

The code is under the [MIT](LICENSE) license. See also the [library and font licenses](codigo-aberto/LICENCAS.md) and the [terms of use](codigo-aberto/instalador/termos/en.md).
<!-- fim -->
<!-- só no TXT
The code is open source, under the MIT license: github.com/luucasviana/comparsa-robrun
fim -->

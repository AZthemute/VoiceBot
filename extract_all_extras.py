import os
import subprocess
from main import arknights_studio_dir, data_dir, Language

"""
Unfortunately the extras audio files don't seem to be sorted.
This method will extract all the extras in order to search through
them all to find the right line.

This file extracts ALL extras. If you only want one, extract it yourself using a command like:

AKStudio/ArknightsStudioCLI.exe ./data/raw/voice_en/extra_en_0.ab -o ./data/extracted -t audio
"""

all_langs = [Language.JP, Language.EN, Language.CN, Language.KR]

if __name__ == "__main__":
    for lang in all_langs:
        for file in os.listdir(f"{data_dir}/raw/voice{lang.folder_suffix()}"):
            if file[0:5] == "extra":
                subprocess.run(
                    f"{arknights_studio_dir}/ArknightsStudioCLI.exe {data_dir}/raw/voice{lang.folder_suffix()}/{file} \
                                -o {data_dir}/extracted -t audio")
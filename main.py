# setup
import os
from collections import defaultdict
import pywikibot
import mwparserfromhell as mp
import subprocess
from pydub import AudioSegment
from enum import Enum
from sys import argv
import time

site = pywikibot.Site(fam='arknights')
site.login()

# change these two accordingly if you put your data or ArknightsStudio elsewhere
data_dir = "./data"
arknights_studio_dir = "./AKstudio"

EXTRACTED_AUDIO_PATH = "assets/torappu/dynamicassets/audio/sound_beta_2/voice"
dialogues = defaultdict(list)

# will be automatically populated, or you can do it yourself if you want for some reason
internal_names = {
    "Amiya": "char_002_amiya",
    "Kal'tsit": "char_003_kalts",
    "Ch'en": "char_010_chen",
    "Texas": "char_102_texas",
    "Exusiai": "char_103_angel",
    "Projekt Red": "char_144_red",
    "Surtr": "char_350_surtr",
    "Ray": "char_4117_ray"
}

times = {}

file_pages_that_exist = defaultdict(list)

class Language(Enum):
    JP = "jp"
    EN = "en"
    CN = "cn"
    KR = "kr"

    def folder_suffix(self):
        return "" if self == Language.JP else f"_{self.value}"

    def wiki_name(self):
        return self.value


class Dialogue:
    def __init__(self, num: int, op_friendly_name: str, category_name: str, wiki_audios: dict, text: str, is_crossover: bool):
        self.num = int(num)
        self.op_friendly_name = op_friendly_name  # storing this for every line isn't efficient but whatever
        self.category_name = category_name  # same here
        self.wiki_audios = wiki_audios.copy()
        self.actual_audios = wiki_audios  # initialise to wiki_audios by default, add to it later
        self.en_text = text
        self.is_crossover = is_crossover
        self.is_extra = True if self.num == 36 or self.num == 37 else False

        if self.num == 35:
            self.en_text = "[[Arknights]]."

        # check which languages this character has
        if is_crossover:
            # again, JP is actually EN for crossovers
            self.actual_audios[Language.JP] = True
        else:
            char_name = get_internal_name(op_friendly_name)
            for language in wiki_audios.keys():
                if os.path.exists(f"{data_dir}/extracted/{EXTRACTED_AUDIO_PATH}{language.folder_suffix()}/{char_name}"):
                    #print(f"{op_friendly_name}'s {language.value} lines have already been extracted.")
                    self.actual_audios[language] = True
                # check if the character even has this language
                elif not os.path.exists(f"{data_dir}/raw/voice{language.folder_suffix()}/{char_name}.ab"):
                    #print(f"{op_friendly_name} does not speak {language.value}.")
                    pass
                else:
                    #print(f"{op_friendly_name} speaks {language.value}.")
                    self.actual_audios[language] = True

        # clean up wiki audios dict

        # get list of pages that should be the wiki audios
        if self.op_friendly_name not in file_pages_that_exist.keys():
            for page in site.allpages(prefix=f"{self.op_friendly_name}-", namespace=6):
                file_pages_that_exist[self.op_friendly_name].append(page)

        # check if the wiki pages exist for this dialogue's langs
        for lang in self.get_wiki_audios():
            page_exists = False

            for page in file_pages_that_exist[self.op_friendly_name]:
                if not page.title().endswith(".ogg"):
                    continue

                if page.title() == "File:" + self.get_wiki_filename(lang):
                    page_exists = True
                    break

            if not page_exists:
                print(f"The page for {lang} {self.num} does not exist, setting false in wiki audios.")
                self.wiki_audios[lang] = False

        #page = pywikibot.Page(site, f"{self.op_friendly_name}-{self.num:003}{filename_lang_suffix}.ogg")

    def needs_wiki_audios(self):
        """
        :return: A list of languages needed on the wiki.
        """
        return [key for key, value in self.wiki_audios.items() if not value]

    def get_wiki_audios(self):
        """
        :return: The languages currently on the wiki.
        """
        return [key for key, value in self.wiki_audios.items() if value]

    def get_wiki_filename(self, language: Language):
        filename_lang_suffix = f"-{language.value.upper()}"
        if language == Language.JP:
            filename_lang_suffix = ""

        return f"{self.op_friendly_name}-{self.num:003}{filename_lang_suffix}.ogg"


def get_internal_name(friendly_name: str):
    """
    :param: friendly_name: The name of the operator
    :return: The internal name of that operator
    """
    if friendly_name in internal_names.keys():
        return internal_names[friendly_name]
    else:
        page = pywikibot.Page(site, f"{friendly_name}")
        wikicode = mp.parse(page.text)
        for template in wikicode.ifilter_templates():
            if template.name.strip() == "Operator infobox":
                internal_names[friendly_name] = template.get('filename').value.strip()
                return internal_names[friendly_name]


def get_op_audios(friendly_name: str):
    page = pywikibot.Page(site, f"{friendly_name}/Dialogue")

    if not page.exists():
        return False

    wikicode = mp.parse(page.text)

    for dialogue in wikicode.ifilter_templates():
        if dialogue.name.strip() == "Operator dialogue cell":
            # skip Anniversary and New Year lines because they (seemingly) have no voiced lines 
            if int(dialogue.get('no').value.strip()) > 37:
                continue

            lines = {
                # if you want to skip any audios, just set them to always be true
                Language.JP: dialogue.has('jp') and dialogue.get('jp').value.strip() == 'true',
                #Language.JP: True, # debug setting
                Language.CN: dialogue.has('cn') and dialogue.get('cn').value.strip() == 'true',
                #Language.CN: False, # debug setting
                Language.EN: dialogue.has('en') and dialogue.get('en').value.strip() == 'true',
                #Language.EN: False, # debug setting
                Language.KR: dialogue.has('kr') and dialogue.get('kr').value.strip() == 'true',
                #Language.KR: False # debug setting
            }

            is_crossover = dialogue.has('crossover') and dialogue.get('crossover').value.strip() == 'true'
            if is_crossover:
                lines = {
                    # "JP" is actually EN. crossovers are weird
                    Language.JP: False,
                    Language.CN: True,
                    Language.EN: True,
                    Language.KR: True,
                }

            # get category name
            category_name = friendly_name

            page = pywikibot.Page(site, f"{friendly_name}")
            wikicode = mp.parse(page.text)
            for template in wikicode.ifilter_templates():
                if template.name.strip() == "Operator info" and template.has('original'):
                    category_name = template.get('original').value.strip()

            # 35 is the Title dialogue, whose text not present in the wikitext
            if dialogue.get('no').value == '35':
                dialogues[get_internal_name(friendly_name)].append(
                    Dialogue(dialogue.get('no').value.strip(), friendly_name, category_name, lines, "", is_crossover))
            else:
                dialogues[get_internal_name(friendly_name)].append(
                    Dialogue(dialogue.get('no').value.strip(), friendly_name, category_name, lines, dialogue.get('dialogue').value, is_crossover))

    return True


def get_line(dialogue: Dialogue):
    for lang, has_lang in dialogue.actual_audios.items():
        if has_lang:
            if dialogue.wiki_audios[lang] is True:
                pass
                #print("Wiki already has " + lang.value.upper())

            # convert to internal name if it isn't already
            char_name = get_internal_name(dialogue.op_friendly_name)

            # check if the lines are already extracted
            if os.path.exists(f"{data_dir}/extracted/{EXTRACTED_AUDIO_PATH}{lang.folder_suffix()}/{char_name}"):
                #print(f"(get_line) {char_name}'s {lang.value} lines have already been extracted.")
                continue
            # check if the character even has this language
            if not os.path.exists(f"{data_dir}/raw/voice{lang.folder_suffix()}/{char_name}.ab"):
                #print(f"(get_line) {char_name} does not speak {lang.value}.")
                continue

            # example cmd:
            # AKStudio/ArknightsStudioCLI.exe ./data/raw/voice_en/extra_en_0.ab -o ./data/extracted -t audio
            subprocess.run(f"{arknights_studio_dir}/ArknightsStudioCLI.exe {data_dir}/raw/voice{lang.folder_suffix()}/{char_name}.ab \
                            -o {data_dir}/extracted -t audio")

            # check if the file was extracted
            # program should crash if it wasn't, can't be bothered to do proper error handling you'll figure it out by
            # the error saying file not found
            dialogue_file = open(f"{data_dir}/extracted/{EXTRACTED_AUDIO_PATH}{lang.folder_suffix()}/{char_name}/CN_{get_num(dialogue.num):003}.wav")


def get_num(wiki_num: int):
    """
    For some reason, the game files are numbered weirdly. This fixes the wiki's
    number of the voice line to what it is in the game files.

    :param wiki_num: Wiki's voice number
    :return: Game file voice number
    """
    # special cases
    if wiki_num == 35:  # Title
        return 37
    if wiki_num == 34:  # Greeting
        return 42
    if wiki_num == 36:  # Anniversary Celebration
        return 44
    if wiki_num == 37:  # New Year Wishes
        return 38
    if wiki_num == 38:  # Birthday - PLACEHOLDER CURRENTLY.
        return -1

    if wiki_num >= 15:
        wiki_num += 2
    if wiki_num >= 35:
        wiki_num += 1
    if wiki_num >= 38:
        wiki_num += 4
    return wiki_num


def upload_line(dialogue: Dialogue):
    char_name = get_internal_name(dialogue.op_friendly_name)
    for language, has_lang in dialogue.actual_audios.items():
        if has_lang:
            if dialogue.wiki_audios[language] is True:
                continue
            local_filename = f"{data_dir}/extracted/{EXTRACTED_AUDIO_PATH}{language.folder_suffix()}/{char_name}/CN_{get_num(dialogue.num):003}.wav"
            local_filename_ogg = f"{data_dir}/extracted/{EXTRACTED_AUDIO_PATH}{language.folder_suffix()}/{char_name}/ogg/CN_{get_num(dialogue.num):003}.ogg"

            wiki_filename = dialogue.get_wiki_filename(language)
            print(f"Uploading voice{language.folder_suffix()}/{char_name}/ogg/CN_{get_num(dialogue.num):003}.ogg to the wiki as {wiki_filename}")

            if not os.path.exists(f"{data_dir}/extracted/{EXTRACTED_AUDIO_PATH}{language.folder_suffix()}/{char_name}/ogg"):
                os.mkdir(f"{data_dir}/extracted/{EXTRACTED_AUDIO_PATH}{language.folder_suffix()}/{char_name}/ogg")

            audio = AudioSegment.from_file(local_filename, format="wav")
            audio.export(local_filename_ogg, format="ogg")

            file_page = pywikibot.FilePage(site, wiki_filename)

            if file_page.exists():
                print(f"Skipping {wiki_filename} because this page already exists.")
                print("Sleeping for 5 seconds.")
                time.sleep(5)
                continue

            # need to make this a variable because it was having issues in the f-string
            license_text = "{{Fairuse4}}"
            file_page.upload(local_filename_ogg,
                             comment=f"Automated upload. Check [[User:{site.username()}|my user page]] for more information.",
                             text=f"==Text==\n{dialogue.en_text}\n== Licensing ==\n{license_text}\n[[Category:{dialogue.category_name}]]\n[[Category:Operator audio]]")


# this MIGHT be deprecated since the wiki has true for all audios now.
def edit_wiki_page(friendly_name: str):
    print(f"Updating {friendly_name}/Dialogue with the new lines...")
    page = pywikibot.Page(site, f"{friendly_name}/Dialogue")
    wikicode = mp.parse(page.text)

    for wiki_dialogue in wikicode.ifilter_templates():
        if wiki_dialogue.name.strip() == "Operator dialogue cell":
            for dialogue in dialogues[get_internal_name(friendly_name)]:
                if int(wiki_dialogue.get('no').value.strip()) == dialogue.num:
                    if dialogue.is_crossover:
                        print("This is a crossover. Adding only audio...")
                        wiki_dialogue.add("audio", "true")
                    else:
                        for lang, has_lang in dialogue.actual_audios.items():
                            if has_lang:
                                wiki_dialogue.add(lang.wiki_name(), "true")
    page.text = wikicode
    page.save(f"Update with newly uploaded dialogues for missing languages. Check [[User:{site.username()}|my user page]] for more information.", minor=False)

    return


def main(op_name: str):
    start_time = time.time()

    success = get_op_audios(op_name)
    if not success:
        print(f"Failed getting {op_name} audios: Dialogue page does not exist.")
        return

    for dialogue_entry in dialogues[get_internal_name(op_name)]:
        get_line(dialogue_entry)
        upload_line(dialogue_entry)
    pass

    # check if all dialogues are filled which means editing the page can be skipped
    for dialogue_entry in dialogues[get_internal_name(op_name)]:
        if not dialogue_entry.needs_wiki_audios():
            times[op_name] = time.time() - start_time
            pass
            #print(f"All dialogues for {op_name} are already filled on the wiki: skipping editing the page.")
            #return

    edit_wiki_page(op_name)

    times[op_name] = time.time() - start_time
    print(f"{op_name} took {times[op_name]} seconds.")


if __name__ == "__main__":
    # parse operators from arguments
    if len(argv) > 1:
        input_string = " ".join(argv[1:])
    else:
        print("Usage: py main.py [character names separated by commas]")
        exit()

    for op in input_string.split(','):
        main(op.strip())

    print("\nTimes for everyone:\n")
    for op, time in times.items():
        print(f"{op}: {time}s")

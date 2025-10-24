# Arknights Wiki Voice Bot
This is a bot that uploads voice lines from Arknights to the [Arknights Terra Wiki](https://arknights.wiki.gg).

This currently does **not** work for personalised voice lines, the birthday voice line, or for operator outfits' voice lines.

## Setup
1. Download [ArknightsStudio](https://github.com/aelurum/AssetStudio/tree/ArknightsStudio) and put it in`./AKstudio` (or somewhere else, then change the `arknights_studio_dir` variable in `main.py`).
2. Obtain raw .ab voice files from Arknights' game data (either directly from the server if you know how, or download them in-game and copy them to your computer) and put them in `./data/raw` (or, again, another folder and change the variable in `main.py`. The actual audio will be extracted by ArknightsStudio.

    **2.1** Note that the `voice` folder is for JP voices.

    **2.2** Your final folder structure before starting should be like:
    ```
    data/
    |- raw/
    | |- voice/
    | | |- # filled with .ab files...
    | |- # repeat with voice_en/, voice_kr/, and voice_cn/
    main.py
    ...etc
    ```
    The program will create the `data/extracted` folder automatically.
3. Create a bot password on the wiki.
4. Set up [pywikibot](https://www.mediawiki.org/wiki/Special:MyLanguage/Manual:Pywikibot/Installation#Configure_Pywikibot) in the same folder as `main.py`. Example config files and the family for the wiki are provided, so you should only need to change the login, but make sure the family name is `arknights`.
5. Run the script with the operators whose voice lines you want to add to the wiki as the argument(s).
    5.1 Example usage: `py main.py Amiya, Exusiai, Texas the Omertosa`

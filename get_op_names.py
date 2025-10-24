from sys import argv
import pywikibot

if __name__ == "__main__":
    # parse operators from arguments
    if len(argv) == 2:
        pass
    else:
        print("Usage: py get_op_names.py [rarity]")
        exit()

site = pywikibot.Site(fam='arknights')
site.login()

print(f"Getting Category:{argv[1]}-star ops...")
cat = pywikibot.Category(site, f'{argv[1]}-star')
for article in cat.articles():
    print(article.title(), end=', ')

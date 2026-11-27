'''
Para distinguir que bot es el que eventualmente tiene problemas,
coloreamos los outputs de cada bot con su color correspondiente

Discord: MAGENTA
Telegram: CYAN
Whatsapp: GREEN

Errores: RED

'''
from datetime import datetime

from colorama import Fore

colors = {
    "discord": Fore.MAGENTA,
    "telegram": Fore.CYAN,
    "whatsapp" : Fore.GREEN
}

def tprint(text: str) -> None:
    '''
    Telegram printer
    '''
    now = datetime.now()
    print(colors["telegram"] + now.strftime("[%Y/%m/%d | %H:%M:%S] ") + text + Fore.RESET)

def dprint(text: str) -> None:
    '''
    Discord printer
    '''
    now = datetime.now()
    print(colors["discord"] + now.strftime("[%Y/%m/%d | %H:%M:%S] ")  + text + Fore.RESET)

# ----------------------------------------------------------------------

def wprint(text: str) -> None:
    '''
    Whatsapp printer

    Funcionalidad para whatsapp quizas se implemente a futuro
    '''
    now = datetime.now()
    print(Fore.GREEN + now.strftime("[%Y/%m/%d | %H:%M:%S] ") + text + Fore.RESET)

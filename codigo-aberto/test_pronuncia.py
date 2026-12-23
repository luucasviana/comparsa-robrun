"""Rodar: python -m unittest test_pronuncia"""
import unittest

from pronuncia import pronunciar

# Lidas por vozes em português e conferidas por um reconhecedor de inglês.
MEDIDAS = {
    "I am friendly": "ai ém frénli",
    "I'm friendly": "ai ém frénli",
    "Don't shoot!": "dôunt chút!",
    "Let's go!": "léts gôu!",
    "Let's play together!": "léts plêi tuguéder!",
    "Sorry, I play alone": "sóri, ai plêi alôun",
    "I am from Brazil": "ai ém frâm brazíl",
    "My English is bad": "mai ínglich iz béd",
    "Speak slowly, please": "spík slôuli, plíz",
    "Slow down, please": "slôu dáun, plíz",
    "Wait for me": "uêit for mí",
    "Wait a second": "uêit a sécand",
    "Come with me": "câm uíd mí",
    "Follow me": "fólou mí",
    "Where are you?": "uér ár iú?",
    "Where is the exit?": "uér iz da égzit?",
    "I don't know": "ai dôunt nôu",
    "I don't understand": "ai dôunt ândersténd",
    "I can't hear you": "ai ként ríer iú",
    "Can you help me?": "kén iú rélp mí?",
    "Help me, please": "rélp mí, plíz",
    "Thank you, bro!": "ténk iú, brôu!",
    "Thanks, man!": "ténks, mén!",
    "No problem": "nôu próblam",
    "Good game!": "gúd guêim!",
    "Nice one!": "náis uán!",
    "Behind you!": "birráind iú!",
    "The police are coming": "da pâlís ár câmin",
    "Let's split the money": "léts splít da mâni",
    "Half for you, half for me": "réf for iú, réf for mí",
    "I need ammo": "ai níd émôu",
    "I have no gun": "ai rév nôu gan",
    "Take the bag": "têik da béag",
    "Get in the car": "guét in da cár",
    "Open the door": "ôupan da dór",
    "I'm on my way": "ai ém ón mai uêi",
    "I'm right here": "ai ém uráit ríer",
    "Go left": "gôu léfit",
    "Go right": "gôu uráit",
    "Run!": "rân!",
    "Stop, please": "stóp, plíz",
    "I don't want trouble": "ai dôunt uónt trâbal",
    "I don't want to fight": "ai dôunt uónt tu fáit",
    "What do you need?": "uât dú iú níd?",
    "Do you want to team up?": "dú iú uónt tu tím âp?",
    "Are you friendly?": "ár iú frénli?",
    "Say it again, please": "sêi ít aguén, plíz",
    "Just me": "djâst mí",
    "I'm new here": "ai ém nú ríer",
    "Maybe later": "mêibi lêiter",
    "See you later": "sí iú lêiter",
    "Good luck!": "gúd lóc!",
    "Sounds good!": "sáunz gúd!",
    "I'm leaving now": "ai ém lívin náu",
    "Don't worry": "dôunt uâri",
    "I trust you": "ai trâst iú",
    "You first": "iú fârst",
    "Give me a minute": "guív mí a mínat",
}


class TestPronuncia(unittest.TestCase):
    def test_as_frases_saem_como_foram_medidas(self):
        for ingles, medida in MEDIDAS.items():
            self.assertEqual(pronunciar(ingles), medida, ingles)

    def test_palavras_fora_das_medidas(self):
        for ingles, grafia in {"right": "uráit", "road": "urôud", "room": "rúm", "sorry": "sóri", "garage": "guerój", "money": "mâni", "behind": "birráind",
                               "thanks": "ténks", "help": "rélp", "you": "iú", "people": "pípal"}.items():
            self.assertEqual(pronunciar(ingles), grafia, ingles)

    def test_palavra_desconhecida_usa_a_grafia_da_ia(self):
        self.assertEqual(pronunciar("Go to zorgblat!", reserva="gou tu zórgblét"), "gôu tu zórgblét!")
        self.assertEqual(pronunciar("Go to zorgblat!", reserva="gou tuzórgblét"), "gou tuzórgblét")
        self.assertEqual(pronunciar("Go to zorgblat!"), "gôu tu zorgblat!")

    def test_numero_e_apostrofo_curvo(self):
        self.assertEqual(pronunciar("Wait 5 minutes", reserva="uêit fáiv mínets"), "uêit fáiv mínats")
        self.assertEqual(pronunciar("Don’t shoot"), "dôunt chút")

    def test_espanhol(self):
        for ingles, grafia in {"I am friendly.": "ai em frénli.", "Don't shoot!": "dount shut!", "Let's play together!": "lets plei tuguéder!",
                               "No fight, please.": "nou fait, plis.", "My English is bad.": "mai ínglish is bad.", "Thanks!": "tenks!",
                               "Wait a sec.": "ueit a sek.", "Slow down, please.": "slou daun, plis.", "No trouble": "nou trábol",
                               "Help me": "jelp mi", "Just me": "yast mi"}.items():
            self.assertEqual(pronunciar(ingles, "es"), grafia, ingles)


if __name__ == "__main__":
    unittest.main()

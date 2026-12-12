"""Browser tests against local Next.js + Django. No external calls."""
import os
import re
import unittest
from playwright.sync_api import sync_playwright, expect

BASE="http://127.0.0.1:3000"
PASSWORD="E2e-only-Password-2026!"
CODE="5837291046"

class BrowserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if os.getenv("COLLECTEZ_E2E")!="1":
            raise RuntimeError("Local disposable tests only")
        cls.pw=sync_playwright().start()
        cls.browser=cls.pw.chromium.launch()
    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()
    def setUp(self):
        self.ctx=self.browser.new_context(viewport={"width":1280,"height":900})
        self.page=self.ctx.new_page()
        self.page.set_default_timeout(15000)
        self.external=[]
        def route(r):
            if r.request.url.startswith(BASE+"/"):
                r.continue_()
            else:
                self.external.append(r.request.url.split("?")[0])
                r.abort()
        self.ctx.route("**/*",route)
    def tearDown(self):
        self.ctx.close()
    def login(self,email):
        p=self.page
        p.goto(BASE+"/login")
        p.get_by_label("Adresse email").fill(email)
        p.get_by_label("Mot de passe",exact=True).fill(PASSWORD)
        p.get_by_role("button",name="Se connecter",exact=True).click()
        expect(p).to_have_url(re.compile(r"/my-account$"))
        expect(p.get_by_role("heading",name=re.compile("Bonjour"))).to_be_visible()
    def test_public_privacy_checkout_and_mobile(self):
        p=self.page
        p.set_viewport_size({"width":390,"height":844})
        p.goto(BASE+"/")
        expect(p.get_by_role("heading",level=1)).to_be_visible()
        expect(p.get_by_text("La solidarité en RDC",exact=True)).to_have_count(0)
        p.get_by_role("button",name="Ouvrir le menu").click()
        p.get_by_role("navigation",name="Navigation mobile").get_by_role("link",name="Les cagnottes").click()
        expect(p.get_by_role("heading",name="Cagnotte de recette E2E")).to_be_visible()
        p.get_by_role("heading",name="Cagnotte de recette E2E").click()
        expect(p.get_by_role("heading",level=1,name="Cagnotte de recette E2E")).to_be_visible()
        expect(p.locator("#contributions").get_by_text("Anonyme",exact=True)).to_be_visible()
        expect(p.locator("#contributions").get_by_text("Montant masqué",exact=True)).to_be_visible()
        self.assertNotIn(CODE,p.locator("#contributions").inner_text())
        self.assertTrue(p.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"))
        p.get_by_role("link",name="Contribuer",exact=True).click()
        expect(p.get_by_text("Les contributions ne sont pas encore activées pour cette cagnotte.")).to_be_visible()
        self.assertFalse(any("epaie.link" in url for url in self.external))
    def test_owner_create_and_publish(self):
        self.login("owner@example.test")
        p=self.page
        p.goto(BASE+"/my-account/campaigns/new")
        p.get_by_label("Titre",exact=True).fill("Collecte créée par Playwright")
        p.get_by_label("Catégorie",exact=True).select_option("solidarite-e2e")
        p.get_by_label("Description",exact=True).fill("Description de recette locale.")
        p.get_by_label("Objectif",exact=True).fill("120")
        p.get_by_label("Numéro de réception (requis à la publication)").fill("+243810000001")
        p.get_by_role("button",name="Enregistrer et continuer").click()
        p.get_by_role("button",name="Voir l’aperçu").click()
        p.get_by_label("Je confirme vouloir rendre cette cagnotte publique.").check()
        p.get_by_role("button",name="Publier",exact=True).click()
        expect(p.get_by_role("heading",name="Votre cagnotte est publiée")).to_be_visible()
        p.get_by_role("link",name="Voir la cagnotte").click()
        expect(p.get_by_role("heading",level=1,name="Collecte créée par Playwright")).to_be_visible()
    def test_donor_receipt_and_access_isolation(self):
        self.login("donor@example.test")
        p=self.page
        p.get_by_role("link",name="Détails",exact=True).first.click()
        expect(p.get_by_text(CODE,exact=True)).to_be_visible()
        expect(p.get_by_role("button",name="Imprimer la confirmation")).to_be_visible()
        self.assertTrue(re.fullmatch(r"[1-9][0-9]{9}",CODE))
        p.goto(BASE+"/backoffice")
        expect(p.get_by_text("Vous n’avez pas les habilitations nécessaires.")).to_be_visible()
        self.assertEqual(self.ctx.request.get(BASE+"/api/v1/backoffice/payments").status,403)
    def test_admin_search_drawer_and_suspension(self):
        self.login("admin@example.test")
        p=self.page
        p.goto(BASE+"/backoffice/payments")
        p.get_by_label("Code de contribution (10 chiffres)").fill(CODE)
        p.get_by_role("button",name="Rechercher",exact=True).click()
        row=p.get_by_role("row").filter(has_text=CODE)
        expect(row).to_have_count(1)
        row.get_by_role("button",name="Détails").click()
        expect(p.get_by_role("dialog")).to_be_visible()
        expect(p.get_by_role("dialog").get_by_text(CODE,exact=True)).to_be_visible()
        p.keyboard.press("Escape")
        expect(p.get_by_role("dialog")).to_have_count(0)
        p.goto(BASE+"/backoffice/campaigns")
        row=p.get_by_role("row").filter(has_text="Cagnotte de recette E2E")
        row.get_by_role("button",name="Suspendre",exact=True).click()
        p.get_by_label("Motif obligatoire").fill("Contrôle de recette automatisé")
        p.get_by_role("dialog").get_by_role("button",name="Confirmer").click()
        expect(row.get_by_role("button",name="Rétablir")).to_be_visible()
        try:
            self.assertEqual(self.ctx.request.get(BASE+"/api/v1/campaigns/recette-e2e").status,404)
        finally:
            row.get_by_role("button",name="Rétablir").click()
            p.get_by_label("Motif obligatoire").fill("Fin du contrôle automatisé")
            p.get_by_role("dialog").get_by_role("button",name="Confirmer").click()
            expect(row.get_by_role("button",name="Suspendre",exact=True)).to_be_visible()
        self.assertEqual(self.ctx.request.get(BASE+"/api/v1/campaigns/recette-e2e").status,200)

if __name__=="__main__":
    unittest.main(verbosity=2)

import json
import os
from dotenv import load_dotenv
from fastapi import FastAPI
from google import genai
from google.genai import types
from pydantic import BaseModel, Field
from fastapi.middleware.cors import CORSMiddleware

load_dotenv()

app = FastAPI(
    title="Module Info ou Intox — API",
    description=(
        "Estimation explicable de la fiabilité d'un texte avec aide de l'IA."
    ),
    version="0.2.0",
)
app.add_middleware(
       CORSMiddleware,
       allow_origins=[
           "http://localhost:5173",
           "http://127.0.0.1:5173",
       ],
       allow_credentials=True,
       allow_methods=["*"],
       allow_headers=["*"],
   )
POIDS = {
    "sources": 0.35,
    "chiffres": 0.25,
    "ton": 0.20,
    "coherence": 0.20,
}


class CriteresNotes(BaseModel):
  sources: float = Field(0.5, ge=0.0, le=1.0)
  chiffres: float = Field(0.5, ge=0.0, le=1.0)
  ton: float = Field(0.5, ge=0.0, le=1.0)
  coherence: float = Field(0.5, ge=0.0, le=1.0)


class AnalyseIAOutput(BaseModel):
  criteres: CriteresNotes
  indices: list[str]
  ce_qui_reste_incertain: list[str]
  explication_ia: str


class TexteRequete(BaseModel):
  texte: str = Field(..., min_length=5, description="Texte à analyser")


def analyse_secours(texte: str) -> AnalyseIAOutput:
  """Analyse de secours sans clé API IA (heuristiques simples + incertitude)."""
  t_lower = texte.lower()
  mots_sources = [
      "étude",
      "rapport",
      "source",
      "selon",
      "publié",
      "institut",
      "université",
      "oms",
      "cnrs",
  ]
  mots_sensationnels = [
      "choc",
      "incroyable",
      "scandale",
      "100%",
      "99%",
      "prouve que",
      "cachent",
      "tout le monde sait",
  ]

  a_source = any(m in t_lower for m in mots_sources)
  a_chiffre = any(ch.isdigit() for ch in texte)
  a_sensation = any(m in t_lower for m in mots_sensationnels)

  note_sources = 0.75 if a_source else 0.25
  note_chiffres = 0.65 if a_chiffre else 0.40
  note_ton = 0.25 if a_sensation else 0.70
  note_coherence = 0.60

  indices = [
      (
          "Présence d'un terme évoquant une source/référence"
          if a_source
          else "Aucune source ou référence explicite repérée"
      ),
      (
          "Présence de données chiffrées dans le texte"
          if a_chiffre
          else "Absence de données chiffrées précises"
      ),
      (
          "Formulations sensationnalistes ou absolues détectées"
          if a_sensation
          else "Ton globalement neutre ou non sensationnaliste"
      ),
  ]

  incertitudes = [
      "Analyse réalisée en mode secours (clé GEMINI_API_KEY absente ou non"
      " configurée)."
  ]
  if not a_source:
    incertitudes.append(
        "Impossible de vérifier l'origine ou la crédibilité de la source."
    )
  if len(texte.strip()) < 150:
    incertitudes.append(
        "Texte court : le contexte complet n'est pas disponible."
    )

  return AnalyseIAOutput(
      criteres=CriteresNotes(
          sources=note_sources,
          chiffres=note_chiffres,
          ton=note_ton,
          coherence=note_coherence,
      ),
      indices=indices,
      ce_qui_reste_incertain=incertitudes,
      explication_ia=(
          "Estimation préliminaire par règles simples en attendant la"
          " clé API Gemini."
      ),
  )


def extraire_indices_avec_ia(texte: str) -> AnalyseIAOutput:
  api_key = os.getenv("GEMINI_API_KEY", "").strip()
  if not api_key or api_key == "votre_cle_api_ici":
    return analyse_secours(texte)

  client = genai.Client(api_key=api_key)
  prompt = (
      "Tu es un assistant d'esprit critique. Analyse le texte suivant pour"
      " repérer des indices de fiabilité, noter 4 critères entre 0.0 et 1.0"
      " (sources: présence/précision de sources vérifiables ; chiffres:"
      " clarté/mesure des statistiques ; ton: absence de sensationnalisme ou"
      " d'absolutisme ; coherence: cohérence interne), lister ce qui reste"
      " incertain et rédiger une explication concise en français.\n\n"
      f"Texte :\n{texte}"
  )

  response = client.models.generate_content(
      model="gemini-2.5-flash",
      contents=prompt,
      config=types.GenerateContentConfig(
          response_mime_type="application/json",
          response_schema=AnalyseIAOutput,
          temperature=0.2,
      ),
  )

  if response.parsed:
    return response.parsed
  return AnalyseIAOutput.model_validate(json.loads(response.text))


@app.get("/")
def accueil():
  return {"statut": "ok", "message": "API Info ou Intox opérationnelle"}


@app.post("/analyser")
def analyser_texte(requete: TexteRequete):
  analyse_ia = extraire_indices_avec_ia(requete.texte)
  c = analyse_ia.criteres

  # 1. Formule mathématique explicable : somme pondérée dans [0, 1]
  score = (
      POIDS["sources"] * c.sources
      + POIDS["chiffres"] * c.chiffres
      + POIDS["ton"] * c.ton
      + POIDS["coherence"] * c.coherence
  )
  score_arrondi = round(score, 3)

  # 2. Estimation mathématique de l'incertitude
  valeurs = [c.sources, c.chiffres, c.ton, c.coherence]
  dispersion = round(max(valeurs) - min(valeurs), 3)
  texte_court = len(requete.texte.strip()) < 150

  indice_incertitude = round(
      min(1.0, 0.45 * dispersion + (0.30 if texte_court else 0.0) + 0.15), 3
  )
  if indice_incertitude >= 0.55:
    niveau_incertitude = "elevee"
  elif indice_incertitude >= 0.30:
    niveau_incertitude = "moyenne"
  else:
    niveau_incertitude = "faible"

  incertitudes_completes = list(analyse_ia.ce_qui_reste_incertain)
  if texte_court and all(
      "court" not in item.lower() for item in incertitudes_completes
  ):
    incertitudes_completes.append(
        "Le texte est court : le contexte et les preuves manquent."
    )

  explication_math = (
      f"Score = 0,35×{c.sources} + 0,25×{c.chiffres} + 0,20×{c.ton} +"
      f" 0,20×{c.coherence} = {score_arrondi}"
      f" ({round(score_arrondi * 100, 1)} %). Incertitude :"
      f" {niveau_incertitude} (indice {indice_incertitude}, dispersion"
      f" {dispersion})."
  )

  return {
      "score_fiabilite": score_arrondi,
      "pourcentage_fiabilite": round(score_arrondi * 100, 1),
      "niveau_incertitude": niveau_incertitude,
      "indice_incertitude": indice_incertitude,
      "criteres": c.model_dump(),
      "poids": POIDS,
      "indices": analyse_ia.indices,
      "ce_qui_reste_incertain": incertitudes_completes,
      "explication": f"{analyse_ia.explication_ia} — {explication_math}",
  }
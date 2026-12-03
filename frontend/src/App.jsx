import { useState } from "react";

const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

export default function App() {
  const [texte, setTexte] = useState("");
  const [chargement, setChargement] = useState(false);
  const [erreur, setErreur] = useState("");
  const [resultat, setResultat] = useState(null);

  async function analyserTexte(e) {
    e.preventDefault();
    setErreur("");

    if (texte.trim().length < 5) {
      setErreur("Veuillez coller ou saisir un texte d'au moins 5 caractères.");
      return;
    }

    setChargement(true);
    try {
      const response = await fetch(`${API_URL}/analyser`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ texte }),
      });

      if (!response.ok) {
        const dataErr = await response.json().catch(() => ({}));
        throw new Error(dataErr.detail || `Erreur HTTP ${response.status}`);
      }

      const data = await response.json();
      setResultat(data);
    } catch (err) {
      setErreur(err.message || "Impossible de contacter l'API FastAPI.");
    } finally {
      setChargement(false);
    }
  }

  return (
    <main
      style={{
        maxWidth: "820px",
        margin: "2rem auto",
        padding: "0 1rem",
        fontFamily: "system-ui, sans-serif",
      }}
    >
      <h1>Info ou intox ? — Estimation de fiabilité</h1>
      <p style={{ color: "#4b5563" }}>
        Collez un texte pour repérer des indices, calculer un score pondéré
        explicable et visualiser ce qui reste incertain.
      </p>

      <form onSubmit={analyserTexte}>
        <textarea
          rows={6}
          value={texte}
          onChange={(e) => setTexte(e.target.value)}
          placeholder="Collez ici l'information ou l'affirmation à analyser..."
          style={{
            width: "100%",
            padding: "0.75rem",
            fontSize: "1rem",
            borderRadius: "8px",
            border: "1px solid #cbd5e1",
            boxSizing: "border-box",
          }}
        />
        <button
          type="submit"
          disabled={chargement}
          style={{
            marginTop: "0.75rem",
            padding: "0.65rem 1.25rem",
            fontSize: "1rem",
            borderRadius: "8px",
            border: "none",
            background: "#2563eb",
            color: "#fff",
            cursor: "pointer",
          }}
        >
          {chargement ? "Analyse en cours..." : "Analyser le texte"}
        </button>
      </form>

      {erreur && (
        <p style={{ color: "#b91c1c", marginTop: "1rem" }}>{erreur}</p>
      )}

      {resultat && (
        <section
          style={{
            marginTop: "1.5rem",
            padding: "1.25rem",
            borderRadius: "10px",
            border: "1px solid #e2e8f0",
            background: "#f8fafc",
          }}
        >
          <h2>
            Score de fiabilité : {resultat.pourcentage_fiabilite} % (
            {resultat.score_fiabilite})
          </h2>
          <p>
            <strong>Niveau d'incertitude :</strong>{" "}
            {resultat.niveau_incertitude} (indice :{" "}
            {resultat.indice_incertitude})
          </p>
          <p>
            <strong>Explication :</strong> {resultat.explication}
          </p>

          <h3>Critères évalués</h3>
          <ul>
            {Object.entries(resultat.criteres || {}).map(([cle, val]) => (
              <li key={cle}>
                <strong>{cle}</strong> : {val} (poids :{" "}
                {resultat.poids?.[cle] ?? "—"})
              </li>
            ))}
          </ul>

          <h3>Indices repérés</h3>
          <ul>
            {(resultat.indices || []).map((item, idx) => (
              <li key={idx}>{item}</li>
            ))}
          </ul>

          <h3>Ce qui reste incertain</h3>
          <ul>
            {(resultat.ce_qui_reste_incertain || []).map((item, idx) => (
              <li key={idx}>{item}</li>
            ))}
          </ul>
        </section>
      )}
    </main>
  );
}

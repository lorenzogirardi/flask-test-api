# La pipeline di pytbak, for dummies

Questa pagina spiega, senza dare niente per scontato, cosa succede da quando modifichi il codice
a quando la modifica è in funzione. Le regole precise sono in
[13-agent-pipeline.md](13-agent-pipeline.md) (in inglese).

## In una frase

Apri una pull request, dei programmi la provano, degli agenti AI la controllano e la sistemano,
e se è tutto verde **va in produzione da sola**.

> ⚠️ Nessuno preme un bottone di approvazione. Se non vuoi che parta ancora, apri la pull request
> come **draft** (bozza).

## Le parole da sapere

| Parola | Cosa vuol dire | Paragone |
|---|---|---|
| **Repository** | La cartella del progetto su GitHub | Il quaderno |
| **Branch** | Una copia di lavoro, dove cambi senza toccare l'originale | La brutta copia |
| **main** | La versione ufficiale | La bella copia |
| **Commit** | Un salvataggio con un messaggio | Una foto del quaderno |
| **Pull request (PR)** | "Ecco le mie modifiche, mettiamole in main" | La richiesta di ricopiare in bella |
| **Merge** | Le modifiche entrano in main | Ricopiato |
| **Workflow** | Un file in `.github/workflows/` che dice cosa fare e quando | Una ricetta |
| **Job** | Un pezzo della ricetta, su un computer pulito | Un cuoco con la sua cucina |
| **Step** | Un singolo comando | Un passaggio |
| **Pipeline** | Tutti i workflow messi in fila | La catena di montaggio |
| **Agente** | Un modello AI con un compito preciso | Un collega con un solo ruolo |

In un workflow, `on:` dice **quando** parte. `uses:` vuol dire "esegui istruzioni scritte altrove".
Qui quasi tutte le istruzioni degli agenti stanno nel repository
[`ci-shared`](https://github.com/lorenzogirardi/ci-shared): in `pytbak` c'è solo il "quando".

## Il viaggio di una modifica

```mermaid
flowchart TD
    A[1. Apri la pull request] --> B[2. PR Checks: le prove vere]
    A --> C[3. Agent Change: gli agenti]
    B -- rosso --> D[Agent CI Failure ripara]
    D --> B
    B -- verde --> E[4. Agent Merge]
    C -- certificata --> E
    E --> F[5. main: costruisce e pubblica l'immagine]
    F --> G[6. ArgoCD aggiorna il cluster di casa]
    F -- rosso --> H[Agent Main Guard torna indietro]
```

### 1. Apri la pull request

Il **titolo** e la **descrizione** sono l'ordine di lavoro che leggono gli agenti. Scrivi cosa deve
fare la modifica.

| Vago | Chiaro |
|---|---|
| "fix" | "Il contatore Redis deve ripartire da zero dopo il riavvio" |

### 2. PR Checks: le prove vere (niente AI)

| Job | Domanda a cui risponde |
|---|---|
| `checks` | Si installa? Il codice è scritto bene? I test passano? L'app parte? |
| `integration` | Funziona con un database PostgreSQL e Redis veri? |
| `image` | L'immagine Docker si costruisce e gira in un piccolo Kubernetes di prova? |
| `workflows` | I file dei workflow sono scritti correttamente? |
| `awareness` | Ci sono segreti o configurazioni rischiose? Avvisa, non blocca |

### 3. Agent Change: la squadra di agenti

Gli agenti **non sono workflow separati**: lavorano uno dopo l'altro dentro `Agent Change`.

| Chi | Cosa fa | Quando lavora |
|---|---|---|
| 🏛️ **Architetto** (apre) | Legge richiesta e codice, scrive il piano (*brief*) | Sempre |
| 👷 **Developer** | Esegue il piano e fa commit sulla tua PR | Non scrive niente se va già bene |
| 👀 **Secondo developer** | Controlla il lavoro, accetta o rimanda indietro (max 3 volte) | Sempre |
| 🧪 **QA** | Aggiunge i test che mancano | Se cambia il codice dell'app |
| 🚒 **SRE** | Guarda i risvolti di funzionamento e infrastruttura | Se serve |
| 🔒 **Security** | Guarda cosa hanno segnalato gli strumenti | Se serve |
| 📚 **Documentazione** | Allinea i documenti | Se parlano di ciò che è cambiato |
| 🏛️ **Architetto** (chiude) | Il piano è stato rispettato? Scrive il riassunto | Sempre |

Il *Docs Architect* è un'altra cosa: parte solo a mano e propone come riorganizzare i documenti.

Alla fine trovi **un solo commento** sulla PR: cosa è successo, il piano, le note di ogni ruolo.

#### Un esempio

PR: "Aggiungi l'endpoint `/api/ora` che restituisce l'ora".

1. L'architetto scrive: serve l'endpoint, serve un test, va citato nella documentazione.
2. Il developer lo completa, se manca qualcosa.
3. Il secondo developer nota che manca il fuso orario e rimanda indietro.
4. QA aggiunge il test.
5. La documentazione aggiorna l'elenco degli endpoint.
6. L'architetto chiude e il commit viene certificato.

(È un esempio inventato per spiegare i ruoli.)

### 3b. Se le prove sono rosse

`Agent CI Failure` legge i log e decide: è sbagliato **il codice** o **il test**? Nel dubbio è il
codice. Corregge e riprova, fino a 3 tentativi di fila.

### 4. Agent Merge

Serve **tutto** questo:

- il commento `Certified at <sha>` (gli agenti hanno finito, proprio su quell'ultimo commit)
- `checks`, `integration`, `image` e `workflows` verdi sullo stesso commit

Se fai un altro commit, la certificazione decade e si ricomincia.

### 5. Su main: il workflow "Python application"

| In ordine | Cosa fa |
|---|---|
| `build` | Installa e prova di nuovo |
| `docker` | Costruisce l'immagine e la pubblica (`lgirardi/pytbak`) |
| scansioni (`security-gate-trivy`, `docker-sbom`, `quality-gate`) | Controlla vulnerabilità, elenca i contenuti, controlla la configurazione |
| `modifygit` | Scrive il nuovo numero di versione in `helm/pytbak/values.yaml` |
| `k8s-check` | Installa tutto in un Kubernetes di prova e fa i test |

Intanto partono `Changelog` (aggiunge una riga a `CHANGELOG.md`) e `AI Release Notes` (commenta la PR).

### 6. In produzione

**ArgoCD**, sul cluster di casa, guarda `main`. Quando vede la versione nuova in
`values.yaml` aggiorna l'app da solo. Questo passaggio non è un workflow di GitHub.

Nota: `modifygit` scrive la versione **prima** che `k8s-check` abbia finito. ArgoCD può quindi
installare una versione che la prova non ha ancora promosso.

## I guardiani

| Chi | Quando | Cosa fa |
|---|---|---|
| `Agent Main Guard` | `main` diventa rosso | Riporta il codice all'ultimo stato buono |
| `Pipeline Health` | Spesso | Cerca lavori bloccati o dimenticati |
| `Pipeline Canary` | Ogni notte | Crea una PR con un errore apposta e controlla che gli agenti lo trovino. Non viene mai unita |

## Cosa devi fare tu

1. Aprire la PR con titolo e descrizione chiari.
2. Aspettare.
3. Leggere il commento degli agenti.

### Quando serve davvero una persona

| Segnale | Cosa vuol dire | Cosa fare |
|---|---|---|
| `agent-abandoned` | Gli agenti si sono arresi | Leggi il motivo nel commento, correggi e fai un nuovo commit |
| `agent-reverted` | La modifica ha rotto `main` ed è stata annullata | Apri una nuova PR |
| Tutte le PR abbandonate insieme | Forse è finito il credito della chiave OpenRouter | Controlla il credito |
| Modifica a `.github/workflows/` | Gli agenti non possono scriverla | La scrivi tu |

## I colori nella pagina Actions

| Vedi | Vuol dire |
|---|---|
| Verde | Fatto |
| Rosso | Qualcosa è fallito: apri e leggi il riassunto |
| `skipped` | Non c'era niente da fare. Normale |
| `cancelled` | Sostituito da un giro più nuovo. Di solito normale |

## Cosa questa pipeline non può garantire

Vale quanto le sue prove. Un errore che nessun test vede passa, e finisce in produzione.

# Modèle de données

## Classification et cycle de vie

| Entité | Données | Sensibilité | Usage |
| --- | --- | --- | --- |
| Caregiver | identité, email, hash de mot de passe | personnelle | accès et propriété |
| User | identité, date de naissance, profils aidants | personnelle sensible par précaution | rappel et appairage |
| Reminder et ReminderStatus | contenu, horaires, réponses | routine potentiellement sensible | planification et historique |
| PushToken et PairingCode | identifiant de terminal et code temporaire | secret opérationnel | notification et appairage |

La durée de conservation, les modalités d effacement et les sauvegardes de production ne sont pas établies par les sources disponibles. Elles restent à définir avant diffusion élargie.

## Entités et invariants

`Caregiver` possède des `User`. Les rappels et codes sont liés à un profil accompagné. Les accès sont contrôlés par propriété côté API. Les statuts de rappel utilisent notamment `PENDING`, `DONE`, `POSTPONED`, `UNABLE` et `MISSED`. Les jetons JWT possèdent un `jti` et peuvent être révoqués.

```mermaid
erDiagram
  CAREGIVER }o--o{ USER : manages
  USER ||--o{ REMINDER : receives
  REMINDER ||--o{ REMINDER_STATUS : records
  USER ||--o{ PUSH_TOKEN : registers
  USER ||--o{ PAIRING_CODE : pairs
```

## Migrations et restauration

Les migrations sont gérées par Alembic et incluent la structure initiale, tokens push, révocation, index, récurrence, journal d escalade, renommage des moments et retrait de la fonctionnalité pilulier. La migration 010 retire les données structurées du pilulier et convertit les rappels liés en rappels ordinaires en supprimant leur clé étrangère. La stratégie de sauvegarde réelle du VPS est inconnue et ne doit pas être supposée.

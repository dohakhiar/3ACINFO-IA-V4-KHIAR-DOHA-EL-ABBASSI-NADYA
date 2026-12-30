// Icônes au trait, dessinées sur une grille de 24. Exemple : <Icone nom="ticket" />
const TRACES = {
  tableau: 'M4 4h7v9H4z M13 4h7v5h-7z M13 11h7v9h-7z M4 15h7v5H4z',
  assistant: 'M4 5h16v11H11l-4 4v-4H4z M8 9h8 M8 12h5',
  ticket: 'M4 6h16v4a2 2 0 0 0 0 4v4H4v-4a2 2 0 0 0 0-4z M14 6v12',
  equipement: 'M3 5h18v11H3z M9 20h6 M12 16v4',
  alerte: 'M12 4 2.5 20h19z M12 10v4 M12 17v.01',
  technicien: 'M20 7a5 5 0 0 1-6.6 5L7 18.5a2 2 0 0 1-2.8-2.8l6.4-6.4A5 5 0 0 1 17 4l-2.6 2.6 2 2z',
  document: 'M6 3h8l4 4v14H6z M14 3v4h4 M9 12h6 M9 16h6',
  journal: 'M5 4h14v16H5z M9 8h6 M9 12h6 M9 16h3',
  reglages: 'M4 7h9 M17 7h3 M15 5v4 M4 17h3 M11 17h9 M9 15v4 M4 12h12 M20 12h0',
  cloche: 'M6 16v-5a6 6 0 0 1 12 0v5l2 2H4z M10 21h4',
  recherche: 'M11 4a7 7 0 1 1 0 14 7 7 0 0 1 0-14z M16 16l5 5',
  menu: 'M4 6h16 M4 12h16 M4 18h16',
  plus: 'M12 5v14 M5 12h14',
  bas: 'M6 9l6 6 6-6',
  retour: 'M19 12H5 M11 6l-6 6 6 6',
  coche: 'M5 13l4 4L19 7',
  info: 'M12 3a9 9 0 1 1 0 18 9 9 0 0 1 0-18z M12 11v6 M12 7.5v.01',
  actualiser: 'M20 11a8 8 0 0 0-14-4L4 9 M4 4v5h5 M4 13a8 8 0 0 0 14 4l2-2 M20 20v-5h-5',
}

export default function Icone({ nom }) {
  return (
    <svg className="icone" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75"
      strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d={TRACES[nom]} />
    </svg>
  )
}

import { useState, type ReactNode } from 'react'
import { clearSession, currentUser, getToken } from './api/client'
import { LoginForm } from './features/auth/LoginForm'
import { CatalogAdmin } from './features/catalog/CatalogAdmin'
import { CatalogSearch } from './features/opac/CatalogSearch'
import { MyReservations } from './features/reservations/MyReservations'
import { CirculationDesk } from './features/circulation/CirculationDesk'
import { ReportsPage } from './features/reports/ReportsPage'
import { UsersAdmin } from './features/users/UsersAdmin'
import './App.css'

type Role = 'bibliotecario' | 'usuario'
type View =
  | 'home'
  | 'search'
  | 'reservations'
  | 'catalog'
  | 'users'
  | 'circulation'
  | 'reports'

interface SessionUser {
  id: number
  name: string
  email: string
  role: Role
}

interface NavItem {
  id: View
  label: string
  roles: Role[]
  icon: 'home' | 'search' | 'bookmark' | 'book' | 'people' | 'arrows' | 'chart'
}

const NAV: NavItem[] = [
  { id: 'home', label: 'Inicio', roles: ['bibliotecario', 'usuario'], icon: 'home' },
  { id: 'search', label: 'Buscar en el catálogo', roles: ['bibliotecario', 'usuario'], icon: 'search' },
  { id: 'reservations', label: 'Mis reservas', roles: ['bibliotecario', 'usuario'], icon: 'bookmark' },
  { id: 'catalog', label: 'Catálogo', roles: ['bibliotecario'], icon: 'book' },
  { id: 'users', label: 'Usuarios', roles: ['bibliotecario'], icon: 'people' },
  { id: 'circulation', label: 'Circulación', roles: ['bibliotecario'], icon: 'arrows' },
  { id: 'reports', label: 'Reportes', roles: ['bibliotecario'], icon: 'chart' },
]

const ACTIONS: Record<Role, { view: View; title: string; description: string }[]> = {
  usuario: [
    { view: 'search', title: 'Encuentra tu próxima lectura', description: 'Buscar en el catálogo' },
    { view: 'reservations', title: 'Sigue tus materiales', description: 'Revisar mis reservas' },
  ],
  bibliotecario: [
    { view: 'circulation', title: 'Préstamos y devoluciones', description: 'Abrir circulación' },
    { view: 'catalog', title: 'Mantén la colección al día', description: 'Gestionar el catálogo' },
    { view: 'reports', title: 'Consulta la actividad', description: 'Ver reportes' },
  ],
}

function NavIcon({ name }: { name: NavItem['icon'] }) {
  const paths: Record<NavItem['icon'], ReactNode> = {
    home: <><path d="m3 10 9-7 9 7" /><path d="M5 9v11h14V9M9 20v-6h6v6" /></>,
    search: <><circle cx="10.8" cy="10.8" r="6.3" /><path d="m16 16 4.5 4.5" /></>,
    bookmark: <path d="M6 4.5A1.5 1.5 0 0 1 7.5 3h9A1.5 1.5 0 0 1 18 4.5V21l-6-4-6 4z" />,
    book: <><path d="M4 5.5A2.5 2.5 0 0 1 6.5 3H20v17H6.5A2.5 2.5 0 0 1 4 17.5z" /><path d="M4 16.5A2.5 2.5 0 0 1 6.5 14H20M8 7h8" /></>,
    people: <><circle cx="9" cy="8" r="3" /><path d="M3.5 20v-1.5A4.5 4.5 0 0 1 8 14h2a4.5 4.5 0 0 1 4.5 4.5V20zM16 5.5a3 3 0 0 1 0 5.8M17 14h.5a4 4 0 0 1 4 4v2h-3" /></>,
    arrows: <><path d="M4 7h14l-3-3M20 17H6l3 3" /><path d="M18 7v4M6 13v4" /></>,
    chart: <><path d="M4 20V4M4 20h17" /><path d="m7 15 4-4 3 2 6-7" /></>,
  }

  return <svg viewBox="0 0 24 24" aria-hidden="true">{paths[name]}</svg>
}

function initials(name: string): string {
  return name
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => part[0]?.toLocaleUpperCase() ?? '')
    .join('')
}

/** Shell de la aplicación con navegación y vistas ajustadas al rol. */
export default function App() {
  const [signedIn, setSignedIn] = useState(() => getToken() !== null)
  const [view, setView] = useState<View>('home')

  if (!signedIn) {
    return <LoginForm onLogin={() => { setSignedIn(true); setView('home') }} />
  }

  const user = currentUser() as SessionUser | null
  const role = user?.role ?? 'usuario'
  const items = NAV.filter((item) => user !== null && item.roles.includes(user.role))

  function signOut() {
    clearSession()
    setSignedIn(false)
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand-lockup">
          <span className="brand-mark" aria-hidden="true">S</span>
          <div>
            <p className="brand-name">SISBIBLIO</p>
            <p className="brand-caption">Biblioteca universitaria</p>
          </div>
        </div>
        <p className="nav-caption">Tu espacio</p>
        <nav aria-label="Secciones">
          {items.map((item) => (
            <button
              key={item.id}
              onClick={() => setView(item.id)}
              aria-current={view === item.id ? 'page' : undefined}
            >
              <span className="nav-glyph"><NavIcon name={item.icon} /></span>
              {item.label}
            </button>
          ))}
        </nav>
        <p className="sidebar-note">Un buen libro siempre encuentra su lugar.</p>
      </aside>

      <div className="app-workspace">
        <header className="app-topbar">
          {user && (
            <div className="account-chip" data-testid="session-user">
              <span className="account-avatar" aria-hidden="true">{initials(user.name)}</span>
              <span className="account-copy">
                <span className="account-name">{user.name} ({user.role})</span>
              </span>
            </div>
          )}
          <button className="quiet-button" onClick={signOut}>Cerrar sesión</button>
        </header>

        <main className="app-main">
          {view === 'home' && (
            <section className="home-view">
              <div className="page-heading">
                <p className="page-kicker">Biblioteca universitaria</p>
                <h2>Bienvenido a SISBIBLIO</h2>
                <p>
                  {user ? `Hola, ${user.name}. ` : ''}
                  {role === 'bibliotecario'
                    ? 'Gestiona la colección y acompaña cada préstamo desde un solo lugar.'
                    : 'Explora la colección y mantén tus reservas siempre a mano.'}
                </p>
              </div>
              <div className="home-actions" aria-label="Accesos directos">
                {ACTIONS[role].map((action) => (
                  <button
                    className="home-action"
                    key={action.view}
                    onClick={() => setView(action.view)}
                  >
                    <strong>{action.title}</strong>
                    <span className="action-description">
                      {action.description}
                    </span>
                  </button>
                ))}
              </div>
            </section>
          )}
          {view === 'search' && <CatalogSearch />}
          {view === 'reservations' && <MyReservations />}
          {view === 'catalog' && <CatalogAdmin />}
          {view === 'users' && <UsersAdmin />}
          {view === 'circulation' && <CirculationDesk />}
          {view === 'reports' && <ReportsPage />}
        </main>
      </div>
    </div>
  )
}

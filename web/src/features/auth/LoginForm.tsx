import { useState, type FormEvent } from 'react'
import { ApiError, api, setSession } from '../../api/client'
import { Toast } from '../../components/Toast'

interface LoginResponse {
  access_token: string
  user: { id: number; name: string; email: string; role: string }
}

/** Formulario de acceso a la biblioteca. */
export function LoginForm({ onLogin }: { onLogin: () => void }) {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)

  async function handleSubmit(event: FormEvent) {
    event.preventDefault()
    try {
      const data = await api<LoginResponse>('/api/auth/login', {
        method: 'POST',
        body: JSON.stringify({ email, password }),
      })
      setSession(data.access_token, data.user)
      onLogin()
    } catch (err) {
      if (err instanceof ApiError) setError(err.detail)
    }
  }

  return (
    <main className="login-page">
      <section className="login-copy" aria-label="Biblioteca universitaria">
        <div className="login-brand">
          <span className="brand-mark" aria-hidden="true">S</span>
          SISBIBLIO
        </div>
        <div>
          <h1>Las ideas también encuentran casa.</h1>
          <p>Un espacio para descubrir, compartir y volver a los libros que importan.</p>
          <div className="book-still-life" aria-hidden="true">
            <span /><span /><span /><span /><span /><span />
          </div>
        </div>
        <footer>Biblioteca universitaria · Catálogo, préstamos y reservas</footer>
      </section>
      <section className="login-panel">
        <div className="login-card">
          <p className="page-kicker">Tu biblioteca, a un paso</p>
          <h2>Iniciar sesión</h2>
          <p className="login-intro">Ingresa con tu cuenta institucional para continuar.</p>
          <form className="login-form" onSubmit={handleSubmit}>
            <label>
              Correo
              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                autoComplete="username"
                required
              />
            </label>
            <label>
              Contraseña
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                autoComplete="current-password"
                required
              />
            </label>
            <Toast message={error} kind="error" onClose={() => setError(null)} />
            <button type="submit">Iniciar sesión</button>
          </form>
        </div>
      </section>
    </main>
  )
}

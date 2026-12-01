import { useEffect, useState, type FormEvent } from 'react'
import { ApiError, api } from '../../api/client'
import { Toast } from '../../components/Toast'

interface ListedUser {
  id: number
  name: string
  email: string
  id_number: string
  user_type: 'alumno' | 'docente' | 'staff'
  role: 'bibliotecario' | 'usuario'
  active: boolean
}

const EMPTY_FORM = {
  name: '',
  email: '',
  id_number: '',
  user_type: 'alumno',
  role: 'usuario',
  password: '',
}

/**
 * Pantalla de gestión de usuarios: alta y desactivación de cuentas
 * (spec user-management: "Solo el bibliotecario gestiona usuarios").
 */
export function UsersAdmin() {
  const [users, setUsers] = useState<ListedUser[]>([])
  const [form, setForm] = useState({ ...EMPTY_FORM })
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)

  async function load() {
    try {
      setUsers(await api<ListedUser[]>('/api/users'))
      setError(null)
    } catch (err) {
      if (err instanceof ApiError) setError(err.detail)
    }
  }

  useEffect(() => {
    void load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  async function handleCreate(event: FormEvent) {
    event.preventDefault()
    try {
      await api<ListedUser>('/api/users', {
        method: 'POST',
        body: JSON.stringify(form),
      })
      setNotice(`Cuenta creada: ${form.email}`)
      setForm({ ...EMPTY_FORM })
      setError(null)
      await load()
    } catch (err) {
      if (err instanceof ApiError) setError(err.detail)
    }
  }

  async function handleDeactivate(userId: number) {
    try {
      await api<ListedUser>(`/api/users/${userId}/deactivate`, { method: 'POST' })
      setNotice('Cuenta desactivada')
      setError(null)
      await load()
    } catch (err) {
      if (err instanceof ApiError) setError(err.detail)
    }
  }

  return (
    <section>
      <h2>Usuarios</h2>
      <Toast message={error} kind="error" onClose={() => setError(null)} />
      <Toast message={notice} onClose={() => setNotice(null)} />

      <h3>Crear cuenta</h3>
      <form onSubmit={handleCreate}>
        <label>
          Nombre
          <input
            value={form.name}
            onChange={(e) => setForm({ ...form, name: e.target.value })}
            required
          />
        </label>
        <label>
          Correo
          <input
            type="email"
            value={form.email}
            onChange={(e) => setForm({ ...form, email: e.target.value })}
            required
          />
        </label>
        <label>
          Identificación
          <input
            value={form.id_number}
            onChange={(e) => setForm({ ...form, id_number: e.target.value })}
            required
          />
        </label>
        <label>
          Tipo
          <select
            value={form.user_type}
            onChange={(e) =>
              setForm({ ...form, user_type: e.target.value as ListedUser['user_type'] })
            }
          >
            <option value="alumno">alumno</option>
            <option value="docente">docente</option>
            <option value="staff">staff</option>
          </select>
        </label>
        <label>
          Rol
          <select
            value={form.role}
            onChange={(e) =>
              setForm({ ...form, role: e.target.value as ListedUser['role'] })
            }
          >
            <option value="usuario">usuario</option>
            <option value="bibliotecario">bibliotecario</option>
          </select>
        </label>
        <label>
          Contraseña
          <input
            type="password"
            value={form.password}
            onChange={(e) => setForm({ ...form, password: e.target.value })}
            minLength={6}
            required
          />
        </label>
        <button type="submit">Crear cuenta</button>
      </form>

      <h3>Cuentas</h3>
      <ul>
        {users.map((user) => (
          <li key={user.id}>
            <strong>{user.name}</strong> — {user.email} ({user.user_type},{' '}
            {user.role}){' '}
            <span data-testid={`state-${user.id}`}>
              {user.active ? 'Activa' : 'Inactiva'}
            </span>
            {user.active && (
              <button onClick={() => handleDeactivate(user.id)}>
                Desactivar
              </button>
            )}
          </li>
        ))}
      </ul>
    </section>
  )
}

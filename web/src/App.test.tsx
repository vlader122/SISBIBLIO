import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import App from './App'

function jsonResponse(body: unknown, status = 200): Response {
  return {
    ok: status >= 200 && status < 300,
    status,
    json: async () => body,
  } as Response
}

function loginAs(role: 'bibliotecario' | 'usuario') {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(jsonResponse({
    access_token: 'token-de-prueba',
    user: { id: 1, name: 'Ana', email: 'ana@uni.edu', role },
  })))
}

beforeEach(() => {
  localStorage.clear()
  vi.restoreAllMocks()
})

describe('App shell', () => {
  it('un usuario sin sesión es redirigido al login', () => {
    render(<App />)

    expect(
      screen.getByRole('heading', { name: 'Iniciar sesión' }),
    ).toBeInTheDocument()
    expect(screen.getByLabelText('Correo')).toBeInTheDocument()
    expect(screen.queryByRole('navigation')).not.toBeInTheDocument()
  })

  it('el login guarda la sesión y muestra el shell con el usuario', async () => {
    loginAs('bibliotecario')
    const user = userEvent.setup()
    render(<App />)

    await user.type(screen.getByLabelText('Correo'), 'ana@uni.edu')
    await user.type(screen.getByLabelText('Contraseña'), 'clave123')
    await user.click(screen.getByRole('button', { name: 'Iniciar sesión' }))

    expect(localStorage.getItem('sisbiblio_token')).toBe('token-de-prueba')
    expect(screen.getByTestId('session-user')).toHaveTextContent(
      'Ana (bibliotecario)',
    )
    expect(screen.getByRole('heading', { name: 'Bienvenido a SISBIBLIO' }))
      .toBeInTheDocument()
  })

  it('la navegación por rol oculta las secciones de gestión al usuario', async () => {
    loginAs('usuario')
    const user = userEvent.setup()
    render(<App />)

    await user.type(screen.getByLabelText('Correo'), 'alumna@uni.edu')
    await user.type(screen.getByLabelText('Contraseña'), 'clave123')
    await user.click(screen.getByRole('button', { name: 'Iniciar sesión' }))

    expect(screen.getByRole('navigation')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Buscar en el catálogo' }))
      .toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Mis reservas' }))
      .toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Reportes' })).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Catálogo' })).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Usuarios' })).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Circulación' })).not.toBeInTheDocument()
  })

  it('el bibliotecario ve las secciones de gestión', async () => {
    loginAs('bibliotecario')
    const user = userEvent.setup()
    render(<App />)

    await user.type(screen.getByLabelText('Correo'), 'ana@uni.edu')
    await user.type(screen.getByLabelText('Contraseña'), 'clave123')
    await user.click(screen.getByRole('button', { name: 'Iniciar sesión' }))

    expect(screen.getByRole('button', { name: 'Catálogo' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Usuarios' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Circulación' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Reportes' })).toBeInTheDocument()
  })
})

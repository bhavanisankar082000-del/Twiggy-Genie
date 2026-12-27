
import { useState } from 'react'
import './App.css'

const API = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000'

function App() {
  const [token, setToken] = useState(localStorage.getItem('twiggy_token') || '')
  const [isLogin, setIsLogin] = useState(true)
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [city, setCity] = useState('Chennai')
  const [diet, setDiet] = useState('veg')
  const [allergens, setAllergens] = useState('')
  const [budget, setBudget] = useState(500)
  const [status, setStatus] = useState('')

  const [message, setMessage] = useState('')
  const [messages, setMessages] = useState([])
  const [toolTrace, setToolTrace] = useState([])
  const [cart, setCart] = useState(null)
  const [loading, setLoading] = useState(false)

  async function handleSubmit(e) {
    e.preventDefault()
    setStatus('Please wait...')

    const endpoint = isLogin ? '/auth/login' : '/auth/signup'
    const body = isLogin
      ? { username, password }
      : {
          username,
          password,
          city,
          diet,
          allergens: allergens.split(',').map(x => x.trim()).filter(Boolean),
          budget: Number(budget)
        }

    try {
      const response = await fetch(`${API}${endpoint}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body)
      })

      const data = await response.json()
      if (!response.ok) throw new Error(data.detail || 'Login failed')

      localStorage.setItem('twiggy_token', data.token)
      setToken(data.token)
      setStatus('')
    } catch (error) {
      setStatus(error.message)
    }
  }

  async function sendMessage(e) {
    e.preventDefault()
    if (!message.trim() || loading) return

    const userMessage = message.trim()
    const updatedMessages = [...messages, { role: 'user', content: userMessage }]

    setMessages(updatedMessages)
    setMessage('')
    setLoading(true)
    setToolTrace([])

    try {
      const response = await fetch(`${API}/agent/chat`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`
        },
        body: JSON.stringify({
          message: userMessage,
           history: messages
        })
      })

      const data = await response.json()
      if (!response.ok) throw new Error(data.detail || 'Genie request failed')

      setMessages([...updatedMessages, {
        role: 'assistant',
        content: data.reply
      }])
      setToolTrace(data.tool_trace || [])
      await refreshCart()
    } catch (error) {
      setMessages([...updatedMessages, {
        role: 'assistant',
        content: `Sorry, something went wrong: ${error.message}`
      }])
    } finally {
      setLoading(false)
    }
  }

  async function refreshCart() {
    try {
      const response = await fetch(`${API}/cart`, {
        headers: { Authorization: `Bearer ${token}` }
      })
      if (response.ok) setCart(await response.json())
    } catch {
      console.log('Cart refresh unavailable')
    }
  }

  function logout() {
    localStorage.removeItem('twiggy_token')
    setToken('')
    setMessages([])
    setCart(null)
    setToolTrace([])
  }

  if (!token) {
    return (
      <div className="app">
        <header className="header">
          <h1>🍔 Twiggy Genie</h1>
          <p>Your AI food ordering assistant</p>
        </header>

        <main className="chat-container">
          <h2>{isLogin ? 'Login' : 'Create Account'}</h2>

          <form className="auth-form" onSubmit={handleSubmit}>
            <input placeholder="Username" value={username}
              onChange={e => setUsername(e.target.value)} required />

            <input type="password" placeholder="Password" value={password}
              onChange={e => setPassword(e.target.value)} required />

            {!isLogin && (
              <>
                <select value={city} onChange={e => setCity(e.target.value)}>
                  {['Chennai', 'Bengaluru', 'Mumbai', 'Delhi', 'Hyderabad', 'Pune'].map(x =>
                    <option key={x}>{x}</option>
                  )}
                </select>

                <select value={diet} onChange={e => setDiet(e.target.value)}>
                  <option value="veg">Vegetarian</option>
                  <option value="nonveg">Non-Vegetarian</option>
                  <option value="jain">Jain</option>
                  <option value="eggetarian">Eggetarian</option>
                </select>

                <input placeholder="Allergens (comma separated)"
                  value={allergens} onChange={e => setAllergens(e.target.value)} />

                <input type="number" min="1" placeholder="Budget in rupees"
                  value={budget} onChange={e => setBudget(e.target.value)} />
              </>
            )}

            <button type="submit">{isLogin ? 'Login' : 'Sign Up'}</button>
          </form>

          <p>{status}</p>
          <p>
            {isLogin ? "Don't have an account?" : 'Already have an account?'}
            <button className="switch-button" type="button"
              onClick={() => { setIsLogin(!isLogin); setStatus('') }}>
              {isLogin ? 'Sign Up' : 'Login'}
            </button>
          </p>
        </main>
      </div>
    )
  }

  return (
    <div className="app">
      <header className="header">
        <h1>🍔 Twiggy Genie</h1>
        <p>Your AI-powered food ordering assistant</p>
        <button onClick={logout}>Logout</button>
      </header>

      <main className="genie-layout">
        <section className="chat-panel">
          <h2>Chat with Genie</h2>

          <div className="messages">
            {messages.length === 0 && (
              <div className="welcome">
                <h3>Hello! I'm Twiggy Genie 👋</h3>
                <p>Ask me to find restaurants, explore menus and order food.</p>
                <p>Example: Find vegetarian restaurants in Chennai.</p>
              </div>
            )}

            {messages.map((item, index) => (
              <div className={`message ${item.role}`} key={index}>
                <strong>{item.role === 'user' ? 'You' : 'Genie'}</strong>
                <p>{item.content}</p>
              </div>
            ))}

            {loading && <p className="loading">Genie is thinking...</p>}
          </div>

          <form className="message-form" onSubmit={sendMessage}>
            <input value={message}
              onChange={e => setMessage(e.target.value)}
              placeholder="What would you like to eat?" />
            <button disabled={loading || !message.trim()}>Send</button>
          </form>
        </section>

        <aside className="side-panel">
          <h2>Cart</h2>
          <button onClick={refreshCart}>Refresh Cart</button>
          {cart ? (
            <>
              <pre>{JSON.stringify(cart, null, 2)}</pre>
            </>
          ) : (
            <p>Your cart is empty or not loaded yet.</p>
          )}

          <h2>Tool Activity</h2>
          {toolTrace.length === 0 ? (
            <p>No tool calls yet.</p>
          ) : (
            toolTrace.map((tool, index) => (
              <div className="tool-card" key={index}>
                <strong>{tool.tool}</strong>
                <pre>{JSON.stringify(tool.arguments, null, 2)}</pre>
                <details>
                  <summary>View result</summary>
                  <pre>{tool.result}</pre>
                </details>
              </div>
            ))
          )}
        </aside>
      </main>
    </div>
  )
}

export default App

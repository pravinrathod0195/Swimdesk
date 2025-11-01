import React, {useState, useEffect} from 'react'
import axios from 'axios'

const API = import.meta.env.VITE_API_BASE || 'http://localhost:8000'

function App(){
  const [tickets, setTickets] = useState([])
  useEffect(()=>{ fetchTickets() },[])
  async function fetchTickets(){
    try{
      const token = localStorage.getItem('token')
      const res = await axios.get(API + '/tickets', { headers: token ? { Authorization: 'Bearer ' + token } : {} })
      setTickets(res.data.items || [])
    }catch(e){ console.error(e) }
  }
  return (
    <div style={{padding:20}}>
      <h1>Support Ticket App (Demo)</h1>
      <ul>
        {tickets.map(t => <li key={t._id}><strong>{t.title}</strong> — {t.status}</li>)}
      </ul>
      <p>Open the backend and register a user to create tickets.</p>
    </div>
  )
}
export default App

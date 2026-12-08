// @vitest-environment jsdom
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import App from './App'

vi.mock('@monaco-editor/react', () => ({default: ({value,onChange}: {value:string;onChange:(value:string)=>void}) => <textarea aria-label="Schema definition" value={value} onChange={e=>onChange(e.target.value)}/> }))
vi.mock('recharts', () => ({ResponsiveContainer: ({children}:{children:React.ReactNode})=><div>{children}</div>, BarChart:()=>null, CartesianGrid:()=>null, XAxis:()=>null, YAxis:()=>null, Tooltip:()=>null, Bar:()=>null}))
const schema='CREATE TABLE employees (id INTEGER, name TEXT);'
function mockApi(generation?:unknown) {
  vi.stubGlobal('fetch', vi.fn(async (url:string, options?:RequestInit) => {
    const body=options?.body?JSON.parse(String(options.body)):{sql:''}
    const path=new URL(url,'http://localhost').pathname
    const data=path==='/api/schemas'?{schemas:[{id:'demo',name:'Demo',schema,questions:['Find employees.']}]}
      :path==='/api/history'?{enabled:false,items:[]}
      :path==='/api/model/info'?{base_model:'Qwen/Qwen2.5-1.5B-Instruct',adapter_available:true,status:'unloaded',device:'unknown',quantization:'none',evaluation_available:true}
      :path==='/api/evaluation'?{metrics:{total_test_examples:30},available:true,methodology:'Recorded',charts:{comparison:false}}
      :path==='/api/generate'||path==='/api/compare'?generation||{sql:'SELECT name FROM employees',model_type:'finetuned',latency_ms:123,is_valid_sql:true,is_safe:true}
      :path==='/api/sql/validate'?{is_valid_sql:true,is_safe:true,schema_valid:body.sql==='SELECT name FROM products',schema_error:body.sql==='SELECT name FROM products'?null:'Column T2.category is not available in the demo database schema.'}
      :path==='/api/sql/execute'?{columns:['name'],rows:[['Widget']],row_count:1,truncated:false}
      :{}
    return new Response(JSON.stringify(data), {status:200,headers:{'Content-Type':'application/json'}})
  }))
}
function renderRoute(route:string){render(<MemoryRouter initialEntries={[route]}><App/></MemoryRouter>)}
beforeEach(()=>{vi.stubGlobal('localStorage',{getItem:()=>null,setItem:()=>{},clear:()=>{}})})
afterEach(()=>{cleanup();vi.unstubAllGlobals()})
describe('Text2SQL UI',()=>{
  it('shows the artifact-backed overview', async()=>{mockApi();renderRoute('/');expect(await screen.findByText('Language meets data.')).toBeTruthy();expect(await screen.findByText('30')).toBeTruthy()})
  it('accepts schema and question, selects model, and displays live result',async()=>{
    mockApi();renderRoute('/playground')
    const editor=await screen.findByLabelText('Schema definition') as HTMLTextAreaElement
    await waitFor(()=>expect(editor.value).toContain('CREATE TABLE'))
    fireEvent.change(screen.getByLabelText('Your question'),{target:{value:'Find employees.'}})
    fireEvent.change(screen.getByLabelText('Model mode'),{target:{value:'finetuned'}})
    fireEvent.click(screen.getByText('Generate SQL'))
    await waitFor(()=>expect(Array.from(document.querySelectorAll('code')).some(x=>x.textContent==='SELECT name FROM employees')).toBe(true))
    const calls=vi.mocked(fetch).mock.calls
    expect(calls.some(([url,opts])=>String(url).endsWith('/api/generate')&&String(opts?.body).includes('Find employees.'))).toBe(true)
  })
  it('blocks missing columns and allows an edited query after validation',async()=>{
    mockApi({sql:'SELECT T2.category FROM customers AS T2',model_type:'finetuned',latency_ms:100,is_valid_sql:true,is_safe:true,schema_valid:false,schema_error:'Column T2.category is not available in the demo database schema.'})
    renderRoute('/playground')
    await screen.findByLabelText('Schema definition')
    fireEvent.change(screen.getByLabelText('Your question'),{target:{value:'List categories.'}})
    fireEvent.click(screen.getByText('Generate SQL'))
    await screen.findByText('Schema mismatch')
    expect((screen.getByRole('button',{name:'Execute SQL'}) as HTMLButtonElement).disabled).toBe(true)
    fireEvent.click(screen.getByText('Edit for execution'))
    fireEvent.change(screen.getByLabelText('SQL to execute (editable copy)'),{target:{value:'SELECT name FROM products'}})
    await waitFor(()=>expect((screen.getByRole('button',{name:'Execute SQL'}) as HTMLButtonElement).disabled).toBe(false))
    fireEvent.click(screen.getByRole('button',{name:'Execute SQL'}))
    expect(await screen.findByText('Widget')).toBeTruthy()
  })
  it('shows both comparison outputs and their agreement status',async()=>{
    mockApi({question:'Find employees.',before:{sql:'SELECT id FROM employees',model_type:'base',latency_ms:90,is_valid_sql:true,is_safe:true},after:{sql:'SELECT name FROM employees',model_type:'finetuned',latency_ms:100,is_valid_sql:true,is_safe:true}})
    renderRoute('/compare')
    await screen.findByLabelText('Schema definition')
    fireEvent.change(screen.getByLabelText('Your question'),{target:{value:'Find employees.'}})
    fireEvent.click(screen.getByText('Compare Models'))
    await waitFor(()=>expect(Array.from(document.querySelectorAll('code')).some(x=>x.textContent==='SELECT id FROM employees')).toBe(true))
    await waitFor(()=>expect(Array.from(document.querySelectorAll('code')).some(x=>x.textContent==='SELECT name FROM employees')).toBe(true))
    expect(screen.getByText('Outputs differ or unavailable')).toBeTruthy()
  })
})

import { useEffect, useMemo, useState } from 'react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'

type Metric = 'sales' | 'units' | 'profit'

type SalesRecord = {
  date: string
  product: string
  category: string
  region: string
  sales: number
  units: number
  profit: number
}

type TrendPoint = {
  date: string
  sales?: number
  units?: number
  profit?: number
}

type DashboardFilters = {
  region: string
  category: string
  days: number
  metric: Metric
}

type DataResponse = {
  data: SalesRecord[]
}

type TrendsResponse = {
  trends: TrendPoint[]
}

type InsightsResponse = {
  insights: string
}

const API_BASE_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000'

const REGIONS = ['North', 'South', 'East', 'West', 'Central']
const CATEGORIES = ['Electronics', 'Home', 'Sports']

const CHART_COLORS = ['#0f766e', '#0ea5e9', '#f59e0b', '#6366f1', '#ef4444']

function toQuery(filters: DashboardFilters): string {
  const params = new URLSearchParams()

  if (filters.region) params.set('region', filters.region)
  if (filters.category) params.set('category', filters.category)
  params.set('days', String(filters.days))

  return params.toString()
}

export default function Dashboard() {
  const [filters, setFilters] = useState<DashboardFilters>({
    region: '',
    category: '',
    days: 30,
    metric: 'sales',
  })

  const [records, setRecords] = useState<SalesRecord[]>([])
  const [trends, setTrends] = useState<TrendPoint[]>([])
  const [insights, setInsights] = useState<string>('')
  const [loading, setLoading] = useState<boolean>(true)
  const [error, setError] = useState<string>('')

  useEffect(() => {
    let active = true

    async function loadDashboardData() {
      setLoading(true)
      setError('')

      const query = toQuery(filters)
      const dataUrl = `${API_BASE_URL}/data?${query}`
      const trendsUrl = `${API_BASE_URL}/trends?${query}&metric=${filters.metric}`
      const insightsUrl = `${API_BASE_URL}/insights`

      try {
        const [dataRes, trendsRes, insightsRes] = await Promise.all([
          fetch(dataUrl),
          fetch(trendsUrl),
          fetch(insightsUrl, {
            method: 'POST',
            headers: {
              'Content-Type': 'application/json',
            },
            body: JSON.stringify({
              region: filters.region || null,
              category: filters.category || null,
              days: filters.days,
              metric: filters.metric,
            }),
          }),
        ])

        if (!dataRes.ok) {
          throw new Error(`Data endpoint failed with status ${dataRes.status}`)
        }
        if (!trendsRes.ok) {
          throw new Error(`Trends endpoint failed with status ${trendsRes.status}`)
        }
        if (!insightsRes.ok) {
          throw new Error(`Insights endpoint failed with status ${insightsRes.status}`)
        }

        const dataJson = (await dataRes.json()) as DataResponse
        const trendsJson = (await trendsRes.json()) as TrendsResponse
        const insightsJson = (await insightsRes.json()) as InsightsResponse

        if (!active) return

        setRecords(dataJson.data ?? [])
        setTrends(trendsJson.trends ?? [])
        setInsights(insightsJson.insights ?? 'No insights available')
      } catch (err) {
        if (!active) return
        const message = err instanceof Error ? err.message : 'Unexpected error'
        setError(message)
        setRecords([])
        setTrends([])
        setInsights('No se pudieron generar insights en este momento.')
      } finally {
        if (active) {
          setLoading(false)
        }
      }
    }

    loadDashboardData()

    return () => {
      active = false
    }
  }, [filters])

  const salesByCategory = useMemo(() => {
    const grouped = new Map<string, number>()

    records.forEach((row) => {
      grouped.set(row.category, (grouped.get(row.category) ?? 0) + row.sales)
    })

    return Array.from(grouped.entries()).map(([category, sales]) => ({
      category,
      sales: Number(sales.toFixed(2)),
    }))
  }, [records])

  const distributionByRegion = useMemo(() => {
    const grouped = new Map<string, number>()

    records.forEach((row) => {
      grouped.set(row.region, (grouped.get(row.region) ?? 0) + row.sales)
    })

    return Array.from(grouped.entries()).map(([region, sales]) => ({
      region,
      sales: Number(sales.toFixed(2)),
    }))
  }, [records])

  return (
    <section className="min-h-screen bg-slate-50 text-slate-900">
      <div className="mx-auto max-w-7xl px-4 py-6 sm:px-6 lg:px-8">
        <header className="mb-6 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
          <h1 className="text-2xl font-semibold tracking-tight">Analytics Dashboard with AI Insights</h1>
          <p className="mt-1 text-sm text-slate-600">
            Cambia filtros para actualizar graficos e insights automaticamente.
          </p>

          <div className="mt-4 grid grid-cols-1 gap-3 md:grid-cols-4">
            <label className="flex flex-col gap-1 text-sm">
              <span className="font-medium text-slate-700">Region</span>
              <select
                value={filters.region}
                onChange={(event) =>
                  setFilters((prev) => ({ ...prev, region: event.target.value }))
                }
                className="rounded-lg border border-slate-300 px-3 py-2"
              >
                <option value="">Todas</option>
                {REGIONS.map((region) => (
                  <option key={region} value={region}>
                    {region}
                  </option>
                ))}
              </select>
            </label>

            <label className="flex flex-col gap-1 text-sm">
              <span className="font-medium text-slate-700">Categoria</span>
              <select
                value={filters.category}
                onChange={(event) =>
                  setFilters((prev) => ({ ...prev, category: event.target.value }))
                }
                className="rounded-lg border border-slate-300 px-3 py-2"
              >
                <option value="">Todas</option>
                {CATEGORIES.map((category) => (
                  <option key={category} value={category}>
                    {category}
                  </option>
                ))}
              </select>
            </label>

            <label className="flex flex-col gap-1 text-sm">
              <span className="font-medium text-slate-700">Dias</span>
              <select
                value={filters.days}
                onChange={(event) =>
                  setFilters((prev) => ({ ...prev, days: Number(event.target.value) }))
                }
                className="rounded-lg border border-slate-300 px-3 py-2"
              >
                <option value={7}>7</option>
                <option value={14}>14</option>
                <option value={30}>30</option>
                <option value={60}>60</option>
                <option value={90}>90</option>
              </select>
            </label>

            <label className="flex flex-col gap-1 text-sm">
              <span className="font-medium text-slate-700">Metrica tendencia</span>
              <select
                value={filters.metric}
                onChange={(event) =>
                  setFilters((prev) => ({ ...prev, metric: event.target.value as Metric }))
                }
                className="rounded-lg border border-slate-300 px-3 py-2"
              >
                <option value="sales">Sales</option>
                <option value="units">Units</option>
                <option value="profit">Profit</option>
              </select>
            </label>
          </div>
        </header>

        {error && (
          <div className="mb-4 rounded-lg border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-700">
            {error}
          </div>
        )}

        {loading && (
          <div className="mb-4 rounded-lg border border-sky-200 bg-sky-50 px-4 py-3 text-sm text-sky-800">
            Cargando datos e insights...
          </div>
        )}

        <div className="grid grid-cols-1 gap-6 xl:grid-cols-12">
          <div className="space-y-6 xl:col-span-8">
            <article className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
              <h2 className="mb-3 text-lg font-semibold">Ventas por categoria</h2>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={salesByCategory}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="category" />
                    <YAxis />
                    <Tooltip />
                    <Legend />
                    <Bar dataKey="sales" fill="#0f766e" name="Sales" />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </article>

            <article className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
              <h2 className="mb-3 text-lg font-semibold">Tendencia diaria</h2>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={trends}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="date" />
                    <YAxis />
                    <Tooltip />
                    <Legend />
                    <Line
                      type="monotone"
                      dataKey={filters.metric}
                      stroke="#0284c7"
                      strokeWidth={2}
                      dot={false}
                      name={filters.metric}
                    />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </article>

            <article className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
              <h2 className="mb-3 text-lg font-semibold">Distribucion por region</h2>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={distributionByRegion}
                      dataKey="sales"
                      nameKey="region"
                      outerRadius={100}
                      label
                    >
                      {distributionByRegion.map((entry, index) => (
                        <Cell key={entry.region} fill={CHART_COLORS[index % CHART_COLORS.length]} />
                      ))}
                    </Pie>
                    <Tooltip />
                    <Legend />
                  </PieChart>
                </ResponsiveContainer>
              </div>
            </article>
          </div>

          <aside className="xl:col-span-4">
            <div className="sticky top-6 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
              <h2 className="mb-3 text-lg font-semibold">Insights IA</h2>
              <p className="mb-3 text-sm text-slate-600">
                Recomendaciones generadas automaticamente a partir de los datos filtrados.
              </p>
              <div className="max-h-[650px] overflow-auto rounded-lg bg-slate-50 p-3">
                {loading ? (
                  <p className="text-sm text-slate-500">Generando insights...</p>
                ) : (
                  <pre className="whitespace-pre-wrap text-sm leading-6 text-slate-800">{insights}</pre>
                )}
              </div>
            </div>
          </aside>
        </div>
      </div>
    </section>
  )
}

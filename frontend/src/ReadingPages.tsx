import { useCallback, useEffect, useMemo, useRef, useState, type ChangeEvent, type FormEvent } from 'react'
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import {
  ArrowLeft,
  ArrowRight,
  BookOpen,
  Bookmark,
  BookMarked,
  Check,
  ChevronDown,
  FileText,
  Globe2,
  Languages,
  Maximize,
  Minus,
  Moon,
  Plus,
  Search,
  Sun,
  Trash2,
  UploadCloud,
} from 'lucide-react'
import ePub, {
  type EpubBook,
  type EpubContents,
  type EpubEngine,
  type EpubLocation,
  type EpubNavigationItem,
  type EpubRendition,
} from 'epubjs'
import {
  getDocument,
  GlobalWorkerOptions,
  TextLayer,
  type PDFDocumentProxy,
  type PDFPageProxy,
} from 'pdfjs-dist'
import pdfWorkerUrl from 'pdfjs-dist/build/pdf.worker.min.mjs?url'
import 'pdfjs-dist/web/pdf_viewer.css'
import { apiFetch, apiRequest } from './api'

GlobalWorkerOptions.workerSrc = pdfWorkerUrl

const languageOptions = [
  'English', 'Kannada', 'Hindi', 'Malayalam', 'Tamil', 'Telugu', 'Sanskrit',
  'Bengali', 'Marathi', 'Gujarati', 'Punjabi', 'Urdu', 'French', 'German',
  'Spanish', 'Japanese', 'Chinese',
]

type DiscoverBook = {
  id: string
  title: string
  author: string
  genre: string
  description: string
  cover: string
  publisher: string
  metadata_source: string
  language: string
  reading_access: 'Read Online' | 'Read Preview' | 'Download Available' | 'External Access' | 'Metadata Only'
  reading_url: string | null
  download_url: string | null
}

type DigitalBook = {
  id: string
  title: string
  author: string
  language: string
  format: 'pdf' | 'epub'
  file_name: string
  file_size: number
  position: string
  page_number: number
  progress_percent: number
  duration_seconds: number
  last_opened_at: string | null
}

type ReaderBookmark = {
  id: string
  digital_book_id?: string
  title?: string
  position: string
  page_number: number
  excerpt: string
  created_at: string
}

const cardClass = 'rounded-[24px] border border-white/70 bg-white/55 p-4 shadow-[0_14px_38px_rgba(32,53,43,0.07)] backdrop-blur-xl sm:p-5'
const fieldClass = 'min-w-0 rounded-full border border-[#dfe8df] bg-white/80 px-4 py-2.5 text-sm text-[#20352B] outline-none focus:border-[#78a888]'
const buttonClass = 'inline-flex items-center justify-center gap-2 rounded-full bg-[#28634C] px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-[#1f533e] disabled:cursor-not-allowed disabled:opacity-50'
const secondaryButtonClass = 'inline-flex items-center justify-center gap-2 rounded-full border border-[#d8e5db] bg-white/75 px-4 py-2.5 text-sm font-semibold text-[#28634C] transition hover:bg-white disabled:opacity-50'

function ErrorMessage({ children }: { children: string }) {
  return <p role="alert" className="rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-sm text-rose-700">{children}</p>
}

function EmptyState({ children }: { children: string }) {
  return <div className="rounded-[20px] border border-dashed border-[#cfe1d5] bg-white/40 p-8 text-center text-sm text-[#597162]">{children}</div>
}

export function DiscoverBooksPage({ readableOnly = false }: { readableOnly?: boolean }) {
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()
  const [query, setQuery] = useState('')
  const [language, setLanguage] = useState(searchParams.get('language') ?? '')
  const [genre, setGenre] = useState('')
  const [books, setBooks] = useState<DiscoverBook[]>([])
  const [loading, setLoading] = useState(false)
  const [searched, setSearched] = useState(false)
  const [error, setError] = useState('')
  const resetIfEmpty = (nextQuery: string, nextLanguage: string, nextGenre: string) => {
    if (nextQuery.trim() || nextLanguage || nextGenre) return
    setBooks([])
    setSearched(false)
    setError('')
    setLoading(false)
  }

  useEffect(() => {
    if (!query.trim() && !language && !genre) return
    let active = true
    const timer = window.setTimeout(() => {
      setLoading(true)
      const params = new URLSearchParams({ q: query.trim(), limit: '30' })
      if (language) params.set('language', language)
      if (genre) params.set('genre', genre)
      void apiRequest<DiscoverBook[]>(`/api/books/search?${params.toString()}`)
        .then((results) => {
          if (!active) return
          setBooks(results.filter((book) => book.metadata_source !== 'catalog'))
          setError('')
          setSearched(true)
        })
        .catch((requestError: unknown) => {
          if (active) setError(requestError instanceof Error ? requestError.message : 'Book discovery is temporarily unavailable.')
        })
        .finally(() => {
          if (active) setLoading(false)
        })
    }, 350)
    return () => {
      active = false
      window.clearTimeout(timer)
    }
  }, [genre, language, query])

  const visibleBooks = readableOnly
    ? books.filter((book) => book.reading_access !== 'Metadata Only')
    : books

  return (
    <section className="space-y-4">
      <div className={cardClass}>
        <p className="text-[10px] font-semibold uppercase tracking-[0.18em] text-[#397B5C]">
          {readableOnly ? 'Rights-aware access' : 'Google Books · Open Library · Project Gutenberg · Internet Archive'}
        </p>
        <h2 className="mt-1 text-xl font-semibold text-[#20352B]">{readableOnly ? 'Books with reading access' : 'Discover books in every language'}</h2>
        <p className="mt-1 max-w-3xl text-sm leading-6 text-[#597162]">
          {readableOnly
            ? 'Preview, read, or visit the source according to its declared availability. Internet Archive access stays subject to its lending rules.'
            : 'Search real provider catalogues by title, author, or ISBN. Access labels describe what each provider makes available; metadata is not reading content.'}
        </p>
        <div className="mt-4 grid gap-2 sm:grid-cols-[minmax(0,1.4fr)_minmax(150px,.8fr)_minmax(150px,.8fr)]">
          <label className={`flex items-center gap-2 ${fieldClass}`}>
            <Search className="h-4 w-4 shrink-0 text-[#718477]" />
            <span className="sr-only">Search title, author or ISBN</span>
            <input value={query} onChange={(event) => { setQuery(event.target.value); resetIfEmpty(event.target.value, language, genre) }} placeholder="Title, author, or ISBN…" className="w-full bg-transparent outline-none placeholder:text-[#89968b]" />
          </label>
          <label className="sr-only" htmlFor="discover-language">Filter by language</label>
          <select id="discover-language" value={language} onChange={(event) => { setLanguage(event.target.value); resetIfEmpty(query, event.target.value, genre) }} className={fieldClass}>
            <option value="">All available languages</option>
            {languageOptions.map((option) => <option key={option} value={option}>{option}</option>)}
          </select>
          <label className="sr-only" htmlFor="discover-genre">Filter by genre</label>
          <input id="discover-genre" value={genre} onChange={(event) => { setGenre(event.target.value); resetIfEmpty(query, language, event.target.value) }} placeholder="Genre (optional)" className={fieldClass} />
        </div>
      </div>

      {error && <ErrorMessage>{error}</ErrorMessage>}
      {loading && <p role="status" className={`${cardClass} text-sm text-[#597162]`}>Searching connected book sources…</p>}
      {!loading && !error && !searched && <EmptyState>Search for a title, author, ISBN, genre, or choose a language to discover verified catalogue records.</EmptyState>}
      {!loading && !error && searched && visibleBooks.length === 0 && (
        <EmptyState>{readableOnly ? 'No matching books with online or preview access were reported by these sources.' : 'No matching catalogue records were returned. Try another title or language.'}</EmptyState>
      )}
      {!loading && !error && visibleBooks.length > 0 && (
        <div className="grid gap-3 md:grid-cols-2 2xl:grid-cols-3">
          {visibleBooks.map((book) => (
            <article key={book.id} className={`${cardClass} flex gap-3`}>
              {book.cover
                ? <img src={book.cover} alt="" className="h-36 w-24 shrink-0 rounded-xl bg-[#edf4ee] object-cover" />
                : <div aria-hidden="true" className="flex h-36 w-24 shrink-0 items-center justify-center rounded-xl bg-[#edf4ee] text-[#7b9581]"><BookOpen className="h-8 w-8" /></div>}
              <div className="flex min-w-0 flex-1 flex-col">
                <div className="flex flex-wrap gap-1.5">
                  <span className="rounded-full bg-[#e8f3ea] px-2.5 py-1 text-[10px] font-semibold text-[#28634C]">{book.language || 'Unknown language'}</span>
                  <span className="rounded-full bg-[#f2efe3] px-2.5 py-1 text-[10px] font-semibold text-[#746b4a]">{book.reading_access}</span>
                </div>
                <h3 className="mt-2 text-sm font-semibold leading-5 text-[#20352B]">{book.title}</h3>
                <p className="mt-1 text-xs text-[#597162]">{book.author || 'Author not listed'}</p>
                <p className="mt-1 text-[10px] text-[#718477]">{book.genre} · {book.metadata_source.replaceAll('_', ' ')}</p>
                <div className="mt-auto flex flex-wrap gap-2 pt-3">
                  {book.reading_url && <a href={book.reading_url} target="_blank" rel="noreferrer" className={secondaryButtonClass}>{book.reading_access === 'Read Preview' ? 'Read preview' : book.reading_access === 'Read Online' ? 'Read online' : 'External access'}<ArrowRight className="h-3.5 w-3.5" /></a>}
                  {book.download_url && <a href={book.download_url} target="_blank" rel="noreferrer" className={secondaryButtonClass} download>Download available<ArrowRight className="h-3.5 w-3.5" /></a>}
                  {book.reading_access === 'Metadata Only' && <span className="text-[10px] text-[#718477]">Metadata only — no reading content is available here.</span>}
                  <button type="button" onClick={() => navigate(`/book/${encodeURIComponent(book.id)}`)} className="rounded-full px-3 py-2 text-[10px] font-semibold text-[#28634C] hover:bg-[#edf5ef]">Book details</button>
                </div>
              </div>
            </article>
          ))}
        </div>
      )}
    </section>
  )
}

export function LanguageExplorerPage() {
  const navigate = useNavigate()
  const [otherLanguage, setOtherLanguage] = useState('')
  return (
    <section className="space-y-4">
      <div className={cardClass}>
        <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-[#e8f3ea] text-[#28634C]"><Globe2 className="h-5 w-5" /></div>
        <h2 className="mt-3 text-xl font-semibold text-[#20352B]">Explore by language</h2>
        <p className="mt-1 text-sm leading-6 text-[#597162]">Choose a language to search provider metadata. Results are only shown when the source reports that language.</p>
        <div className="mt-4 grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
          {languageOptions.map((language) => (
            <button key={language} type="button" onClick={() => navigate(`/discover?language=${encodeURIComponent(language)}`)} className="flex items-center justify-between rounded-2xl border border-white/75 bg-white/60 px-4 py-3 text-left text-sm font-medium text-[#28634C] transition hover:bg-white">
              <span>{language}</span><ArrowRight className="h-4 w-4" />
            </button>
          ))}
        </div>
        <form onSubmit={(event) => { event.preventDefault(); if (otherLanguage.trim()) navigate(`/discover?language=${encodeURIComponent(otherLanguage.trim())}`) }} className="mt-4 flex flex-col gap-2 sm:flex-row">
          <label className="sr-only" htmlFor="other-language">Search another language</label>
          <input id="other-language" value={otherLanguage} onChange={(event) => setOtherLanguage(event.target.value)} placeholder="Another language reported by a source…" className={`${fieldClass} flex-1`} />
          <button type="submit" className={buttonClass} disabled={!otherLanguage.trim()}>Explore</button>
        </form>
      </div>
    </section>
  )
}

export function MyReadingPage() {
  const navigate = useNavigate()
  const [books, setBooks] = useState<DigitalBook[]>([])
  const [loading, setLoading] = useState(true)
  const [uploading, setUploading] = useState(false)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const [title, setTitle] = useState('')
  const [author, setAuthor] = useState('')
  const [language, setLanguage] = useState('English')
  const [file, setFile] = useState<File | null>(null)

  useEffect(() => {
    let active = true
    void (async () => {
      try {
        const nextBooks = await apiRequest<DigitalBook[]>('/api/reading')
        if (active) {
          setBooks(nextBooks)
          setError('')
        }
      } catch (requestError) {
        if (active) setError(requestError instanceof Error ? requestError.message : 'Could not load your reading shelf.')
      } finally {
        if (active) setLoading(false)
      }
    })()
    return () => {
      active = false
    }
  }, [])

  const handleUpload = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    if (!file) return
    if (!/\.(pdf|epub)$/i.test(file.name)) {
      setError('Choose an EPUB or PDF file.')
      return
    }
    if (file.size > 25 * 1024 * 1024) {
      setError('Book files must be 25 MB or smaller.')
      return
    }
    setUploading(true)
    setError('')
    setMessage('')
    try {
      const formData = new FormData()
      formData.set('file', file)
      if (title.trim()) formData.set('title', title.trim())
      formData.set('author', author.trim())
      formData.set('language', language)
      const uploaded = await apiRequest<DigitalBook>('/api/digital-books/upload', { method: 'POST', body: formData })
      setBooks((current) => [uploaded, ...current])
      setTitle('')
      setAuthor('')
      setFile(null)
      setMessage('Your private book is ready to read.')
      navigate(`/reader/${encodeURIComponent(uploaded.id)}`)
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : 'The book could not be uploaded.')
    } finally {
      setUploading(false)
    }
  }

  const removeBook = async (book: DigitalBook) => {
    if (!window.confirm(`Remove "${book.title}" and its reading progress?`)) return
    try {
      await apiRequest(`/api/digital-books/${encodeURIComponent(book.id)}`, { method: 'DELETE' })
      setBooks((current) => current.filter((entry) => entry.id !== book.id))
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : 'The book could not be removed.')
    }
  }

  const totalMinutes = Math.floor(books.reduce((total, book) => total + book.duration_seconds, 0) / 60)
  const activeBooks = books.filter((book) => book.progress_percent > 0 && book.progress_percent < 100)

  return (
    <section className="space-y-4">
      <div className="grid gap-3 sm:grid-cols-3">
        <div className={cardClass}><p className="text-xs text-[#718477]">Private books</p><p className="mt-1 text-2xl font-semibold text-[#20352B]">{books.length}</p></div>
        <div className={cardClass}><p className="text-xs text-[#718477]">In progress</p><p className="mt-1 text-2xl font-semibold text-[#20352B]">{activeBooks.length}</p></div>
        <div className={cardClass}><p className="text-xs text-[#718477]">Tracked reading time</p><p className="mt-1 text-2xl font-semibold text-[#20352B]">{totalMinutes} <span className="text-sm">min</span></p></div>
      </div>
      <div className={cardClass}>
        <h2 className="text-lg font-semibold text-[#20352B]">Upload your own book</h2>
        <p className="mt-1 text-sm leading-6 text-[#597162]">Only upload books you are legally entitled to use. EPUB and PDF files up to 25 MB are stored privately in your account.</p>
        <form onSubmit={(event) => void handleUpload(event)} className="mt-4 grid gap-3 sm:grid-cols-2">
          <label className="text-xs font-medium text-[#597162]">Title <input value={title} onChange={(event) => setTitle(event.target.value)} maxLength={300} placeholder="Use the file name if blank" className={`${fieldClass} mt-1 w-full`} /></label>
          <label className="text-xs font-medium text-[#597162]">Author <input value={author} onChange={(event) => setAuthor(event.target.value)} maxLength={300} className={`${fieldClass} mt-1 w-full`} /></label>
          <label className="text-xs font-medium text-[#597162]">Language
            <select value={language} onChange={(event) => setLanguage(event.target.value)} className={`${fieldClass} mt-1 w-full`}>
              {languageOptions.map((option) => <option key={option} value={option}>{option}</option>)}
              <option value="Other">Other / not listed</option>
            </select>
          </label>
          <label className="text-xs font-medium text-[#597162]">EPUB or PDF file
            <input type="file" accept=".epub,.pdf,application/pdf,application/epub+zip" onChange={(event: ChangeEvent<HTMLInputElement>) => setFile(event.target.files?.[0] ?? null)} className="mt-1 block w-full rounded-2xl border border-[#dfe8df] bg-white/80 p-2 text-xs text-[#20352B] file:mr-3 file:rounded-full file:border-0 file:bg-[#e8f3ea] file:px-3 file:py-2 file:text-xs file:font-semibold file:text-[#28634C]" />
          </label>
          <div className="sm:col-span-2">
            <button type="submit" disabled={!file || uploading} className={buttonClass}><UploadCloud className="h-4 w-4" />{uploading ? 'Uploading…' : 'Upload and read'}</button>
          </div>
        </form>
        {error && <div className="mt-3"><ErrorMessage>{error}</ErrorMessage></div>}
        {message && <p role="status" className="mt-3 text-sm text-[#28634C]">{message}</p>}
      </div>
      <div className={cardClass}>
        <div className="flex flex-wrap items-end justify-between gap-2"><div><h2 className="text-lg font-semibold text-[#20352B]">Continue reading</h2><p className="text-sm text-[#597162]">Your uploaded books and saved positions.</p></div><Link to="/bookmarks" className="text-sm font-semibold text-[#28634C]">View bookmarks</Link></div>
        {loading && <p role="status" className="mt-4 text-sm text-[#597162]">Loading your reading shelf…</p>}
        {!loading && books.length === 0 && <div className="mt-4"><EmptyState>Your private shelf is empty. Upload a legally obtained EPUB or PDF to begin reading.</EmptyState></div>}
        <div className="mt-4 grid gap-3 md:grid-cols-2">
          {books.map((book) => (
            <article key={book.id} className="rounded-2xl border border-white/75 bg-white/55 p-4">
              <div className="flex items-start gap-3">
                <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-[#e8f3ea] text-[#28634C]"><FileText className="h-5 w-5" /></div>
                <div className="min-w-0 flex-1"><h3 className="truncate text-sm font-semibold text-[#20352B]">{book.title}</h3><p className="mt-0.5 text-xs text-[#597162]">{book.author || 'Author not listed'} · {book.language} · {book.format.toUpperCase()}</p></div>
                <button type="button" onClick={() => void removeBook(book)} aria-label={`Remove ${book.title}`} className="rounded-full p-2 text-[#718477] hover:bg-rose-50 hover:text-rose-600"><Trash2 className="h-4 w-4" /></button>
              </div>
              <div className="mt-4"><div className="mb-1 flex justify-between text-[10px] text-[#718477]"><span>{book.progress_percent ? `Page ${book.page_number}` : 'Not started'}</span><span>{Math.round(book.progress_percent)}%</span></div><div className="h-2 overflow-hidden rounded-full bg-[#e4ece5]"><div className="h-full rounded-full bg-[#4b8c63]" style={{ width: `${book.progress_percent}%` }} /></div></div>
              <button type="button" onClick={() => navigate(`/reader/${encodeURIComponent(book.id)}`)} className={`${buttonClass} mt-3 w-full`}>{book.progress_percent > 0 ? 'Continue reading' : 'Start reading'}<ArrowRight className="h-4 w-4" /></button>
              {book.last_opened_at && <p className="mt-2 text-center text-[10px] text-[#89968b]">Last opened {new Date(book.last_opened_at).toLocaleString()}</p>}
            </article>
          ))}
        </div>
      </div>
    </section>
  )
}

export function BookmarksPage() {
  const navigate = useNavigate()
  const [bookmarks, setBookmarks] = useState<ReaderBookmark[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  useEffect(() => {
    let active = true
    void apiRequest<ReaderBookmark[]>('/api/bookmarks')
      .then((entries) => { if (active) setBookmarks(entries) })
      .catch((requestError: unknown) => { if (active) setError(requestError instanceof Error ? requestError.message : 'Could not load bookmarks.') })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [])

  const removeBookmark = async (bookmarkId: string) => {
    try {
      await apiRequest(`/api/bookmarks/${encodeURIComponent(bookmarkId)}`, { method: 'DELETE' })
      setBookmarks((current) => current.filter((bookmark) => bookmark.id !== bookmarkId))
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : 'Could not remove this bookmark.')
    }
  }

  return (
    <section className={cardClass}>
      <h2 className="text-lg font-semibold text-[#20352B]">Saved pages and passages</h2>
      <p className="mt-1 text-sm text-[#597162]">Bookmarks are private to your account and can be reopened in your uploaded books.</p>
      {error && <div className="mt-3"><ErrorMessage>{error}</ErrorMessage></div>}
      {loading && <p role="status" className="mt-4 text-sm text-[#597162]">Loading bookmarks…</p>}
      {!loading && bookmarks.length === 0 && !error && <div className="mt-4"><EmptyState>Bookmarks you add while reading will appear here.</EmptyState></div>}
      <div className="mt-4 space-y-3">
        {bookmarks.map((bookmark) => (
          <article key={bookmark.id} className="rounded-2xl border border-white/75 bg-white/60 p-4">
            <div className="flex items-start justify-between gap-3">
              <button type="button" onClick={() => navigate(`/reader/${encodeURIComponent(bookmark.digital_book_id ?? '')}?position=${encodeURIComponent(bookmark.position)}`)} className="min-w-0 flex-1 text-left">
                <span className="text-sm font-semibold text-[#20352B]">{bookmark.title}</span>
                <span className="ml-2 text-xs text-[#718477]">Page {bookmark.page_number}</span>
                {bookmark.excerpt && <span className="mt-2 block line-clamp-3 text-sm leading-6 text-[#597162]">“{bookmark.excerpt}”</span>}
                <span className="mt-2 block text-[10px] text-[#89968b]">{new Date(bookmark.created_at).toLocaleString()}</span>
              </button>
              <button type="button" onClick={() => void removeBookmark(bookmark.id)} aria-label="Remove bookmark" className="rounded-full p-2 text-[#718477] hover:bg-rose-50 hover:text-rose-600"><Trash2 className="h-4 w-4" /></button>
            </div>
          </article>
        ))}
      </div>
    </section>
  )
}

function flattenToc(items: EpubNavigationItem[]): EpubNavigationItem[] {
  return items.flatMap((item) => [item, ...flattenToc(item.subitems ?? [])])
}

function PdfPage({ document, pageNumber, scale, fontFamily, onError }: { document: PDFDocumentProxy; pageNumber: number; scale: number; fontFamily: string; onError: (message: string) => void }) {
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const textLayerRef = useRef<HTMLDivElement>(null)
  useEffect(() => {
    let cancelled = false
    let renderTask: ReturnType<PDFPageProxy['render']> | undefined
    let textLayer: TextLayer | undefined
    const textLayerContainer = textLayerRef.current
    void document.getPage(pageNumber).then(async (page) => {
      if (cancelled) return
      const viewport = page.getViewport({ scale })
      const canvas = canvasRef.current
      const layerContainer = textLayerContainer
      const context = canvas?.getContext('2d')
      if (!canvas || !layerContainer || !context) throw new Error('Could not render this PDF page.')
      canvas.width = Math.ceil(viewport.width)
      canvas.height = Math.ceil(viewport.height)
      canvas.style.width = `${viewport.width}px`
      canvas.style.height = `${viewport.height}px`
      layerContainer.style.width = `${viewport.width}px`
      layerContainer.style.height = `${viewport.height}px`
      layerContainer.replaceChildren()
      renderTask = page.render({ canvasContext: context, viewport })
      await renderTask.promise
      if (cancelled) return
      const textContent = await page.getTextContent()
      textLayer = new TextLayer({ textContentSource: textContent, container: layerContainer, viewport })
      await textLayer.render()
    }).catch((renderError: unknown) => {
      if (!cancelled) onError(renderError instanceof Error ? renderError.message : 'Could not render this PDF page.')
    })
    return () => {
      cancelled = true
      renderTask?.cancel()
      textLayer?.cancel()
      textLayerContainer?.replaceChildren()
    }
  }, [document, fontFamily, onError, pageNumber, scale])

  return (
    <div className="mx-auto max-w-full overflow-auto rounded-xl bg-white p-2 shadow-lg">
      <div className="pdf-page-wrap relative mx-auto max-w-full" style={{ width: `${612 * scale}px`, fontFamily }}>
        <canvas ref={canvasRef} className="block h-auto max-w-full" />
        <div ref={textLayerRef} className="textLayer" />
      </div>
    </div>
  )
}

export function ReaderPage() {
  const { id = '' } = useParams()
  const [searchParams] = useSearchParams()
  const epubHostRef = useRef<HTMLDivElement>(null)
  const renditionRef = useRef<EpubRendition | null>(null)
  const epubBookRef = useRef<EpubBook | null>(null)
  const sessionIdRef = useRef('')
  const saveTimerRef = useRef<number | null>(null)
  const latestPositionRef = useRef('0')
  const latestPageRef = useRef(1)
  const latestPercentRef = useRef(0)
  const [book, setBook] = useState<DigitalBook | null>(null)
  const [pdfDocument, setPdfDocument] = useState<PDFDocumentProxy | null>(null)
  const [rendition, setRendition] = useState<EpubRendition | null>(null)
  const [toc, setToc] = useState<EpubNavigationItem[]>([])
  const [pageNumber, setPageNumber] = useState(1)
  const [pageCount, setPageCount] = useState(0)
  const [position, setPosition] = useState('0')
  const [progressPercent, setProgressPercent] = useState(0)
  const [fontSize, setFontSize] = useState(18)
  const [lineSpacing, setLineSpacing] = useState(1.7)
  const [fontFamily, setFontFamily] = useState('serif')
  const [theme, setTheme] = useState<'light' | 'dark' | 'sepia'>('light')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [selectedText, setSelectedText] = useState('')
  const [targetLanguage, setTargetLanguage] = useState('English')
  const [translation, setTranslation] = useState('')
  const [translating, setTranslating] = useState(false)
  const [bookmarks, setBookmarks] = useState<ReaderBookmark[]>([])
  const [showToc, setShowToc] = useState(false)
  const bookmarkPosition = searchParams.get('position')

  const colors = theme === 'dark'
    ? { panel: 'bg-[#202622] text-[#ecf2e8]', canvas: 'bg-[#2d332f]', muted: 'text-[#b5c3b6]' }
    : theme === 'sepia'
      ? { panel: 'bg-[#f3ead8] text-[#433b2d]', canvas: 'bg-[#e9ddc6]', muted: 'text-[#786b54]' }
      : { panel: 'bg-[#fffef9] text-[#20352B]', canvas: 'bg-[#eef4ef]', muted: 'text-[#597162]' }
  const contents = useMemo(() => flattenToc(toc), [toc])

  const saveProgress = useCallback((nextPosition: string, page: number, percent: number) => {
    latestPositionRef.current = nextPosition
    latestPageRef.current = page
    latestPercentRef.current = percent
    setPosition(nextPosition)
    setPageNumber(page)
    setProgressPercent(percent)
    if (saveTimerRef.current !== null) window.clearTimeout(saveTimerRef.current)
    saveTimerRef.current = window.setTimeout(() => {
      void apiRequest(`/api/reading/${encodeURIComponent(id)}/progress`, {
        method: 'PUT',
        body: JSON.stringify({ position: nextPosition || '0', page_number: page, progress_percent: percent, duration_seconds: 0 }),
      }).catch((requestError: unknown) => setError(requestError instanceof Error ? requestError.message : 'Could not save your reading position.'))
    }, 900)
  }, [id])

  useEffect(() => {
    let active = true
    let localRendition: EpubRendition | null = null
    let localBook: EpubBook | null = null
    let localEpubEngine: EpubEngine | null = null
    let localPdfDocument: PDFDocumentProxy | null = null
    void (async () => {
      setLoading(true)
      setError('')
      try {
        const [metadata, fileResponse, savedBookmarks] = await Promise.all([
          apiRequest<DigitalBook>(`/api/digital-books/${encodeURIComponent(id)}`),
          apiFetch(`/api/digital-books/${encodeURIComponent(id)}/content`),
          apiRequest<ReaderBookmark[]>(`/api/digital-books/${encodeURIComponent(id)}/bookmarks`),
        ])
        const bytes = new Uint8Array(await fileResponse.arrayBuffer())
        if (!active) return
        setBook(metadata)
        setPosition(metadata.position || '0')
        setPageNumber(metadata.page_number || 1)
        setProgressPercent(metadata.progress_percent || 0)
        latestPositionRef.current = metadata.position || '0'
        latestPageRef.current = metadata.page_number || 1
        latestPercentRef.current = metadata.progress_percent || 0
        setBookmarks(savedBookmarks)
        if (metadata.format === 'pdf') {
          const document = await getDocument({ data: bytes }).promise
          if (!active) { await document.destroy(); return }
          localPdfDocument = document
          setPdfDocument(document)
          setPageCount(document.numPages)
          const bookmarkedPage = bookmarkPosition === null ? null : Number(bookmarkPosition) + 1
          const initialPage = Math.min(
            Math.max(1, Number.isInteger(bookmarkedPage) && bookmarkedPage !== null ? bookmarkedPage : metadata.page_number || 1),
            document.numPages,
          )
          setPageNumber(initialPage)
          latestPageRef.current = initialPage
          latestPositionRef.current = String(initialPage - 1)
          setPosition(String(initialPage - 1))
          setProgressPercent(document.numPages ? (initialPage / document.numPages) * 100 : 0)
          latestPercentRef.current = document.numPages ? (initialPage / document.numPages) * 100 : 0
          saveProgress(
            String(initialPage - 1),
            initialPage,
            document.numPages ? Math.round((initialPage / document.numPages) * 100) : 0,
          )
        } else {
          await new Promise<void>((resolve) => requestAnimationFrame(() => resolve()))
          if (!active) return
          if (!epubHostRef.current) throw new Error('The EPUB reader could not be initialized.')
          localEpubEngine = await ePub()
          localBook = await localEpubEngine.open(bytes)
          if (!active) { localBook.destroy(); return }
          localRendition = new ePub.Rendition(localBook.manifest, {
            width: '100%',
            height: 'min(72vh, 900px)',
            flow: 'paginated',
            spread: 'none',
            allowScriptedContent: false,
            manager: ePub.ViewManagers.default,
            view: ePub.Views.iframe,
          })
          await localRendition.attachTo(epubHostRef.current)
          await localRendition.display(bookmarkPosition || (metadata.position !== '0' ? metadata.position : undefined))
          if (!active) { localRendition.destroy(); localBook.destroy(); return }
          renditionRef.current = localRendition
          epubBookRef.current = localBook
          setRendition(localRendition)
          setToc(localBook.navigation.toc ?? [])
          localRendition.on('relocated', (location) => {
            if (typeof location === 'string') return
            const current = location as EpubLocation
            const displayed = current.start.displayed
            saveProgress(current.start.cfi, displayed.page || 1, Math.round((current.start.percentage || 0) * 100))
          })
          localRendition.on('selected', (cfi, contents?: EpubContents) => {
            if (typeof cfi !== 'string') return
            setPosition(cfi)
            const selected = contents?.window.getSelection()?.toString().trim()
            if (selected) setSelectedText(selected.slice(0, 3000))
          })
        }
        const session = await apiRequest<{ id: string }>(`/api/reading/${encodeURIComponent(id)}/sessions`, { method: 'POST' })
        if (active) sessionIdRef.current = session.id
      } catch (loadError) {
        if (active) setError(loadError instanceof Error ? loadError.message : 'The book could not be opened.')
      } finally {
        if (active) setLoading(false)
      }
    })()
    return () => {
      active = false
      if (saveTimerRef.current !== null) {
        window.clearTimeout(saveTimerRef.current)
        void apiRequest(`/api/reading/${encodeURIComponent(id)}/progress`, {
          method: 'PUT',
          body: JSON.stringify({
            position: latestPositionRef.current || '0',
            page_number: latestPageRef.current,
            progress_percent: latestPercentRef.current,
            duration_seconds: 0,
          }),
        }).catch((saveError: unknown) => console.error('Could not save reading progress.', saveError))
      }
      const sessionId = sessionIdRef.current
      if (sessionId) {
        void apiRequest(`/api/reading/sessions/${encodeURIComponent(sessionId)}`, { method: 'PATCH' })
          .catch((sessionError: unknown) => console.error('Could not save reading session.', sessionError))
        sessionIdRef.current = ''
      }
      renditionRef.current?.destroy()
      epubBookRef.current?.destroy()
      localEpubEngine?.destroy()
      renditionRef.current = null
      epubBookRef.current = null
      void localPdfDocument?.destroy()
    }
  }, [bookmarkPosition, id, saveProgress])

  useEffect(() => {
    if (!pdfDocument) return
    const updateSelection = () => {
      const selected = window.getSelection()?.toString().trim()
      if (selected) setSelectedText(selected.slice(0, 3000))
    }
    document.addEventListener('selectionchange', updateSelection)
    return () => document.removeEventListener('selectionchange', updateSelection)
  }, [pdfDocument])

  useEffect(() => {
    if (!rendition || book?.format !== 'epub') return
    const font = fontFamily === 'sans' ? 'system-ui, sans-serif' : fontFamily === 'dyslexic' ? 'Arial, sans-serif' : '"Noto Serif", "Noto Serif Kannada", "Noto Serif Devanagari", "Noto Serif Malayalam", "Noto Serif Tamil", "Noto Serif Telugu", Georgia, serif'
    const foreground = theme === 'dark' ? '#ecf2e8' : theme === 'sepia' ? '#433b2d' : '#20352b'
    const background = theme === 'dark' ? '#202622' : theme === 'sepia' ? '#f3ead8' : '#fffef9'
    rendition.themes.default({
      body: {
        color: foreground,
        background,
        'font-family': font,
        'font-size': `${fontSize}px`,
        'line-height': String(lineSpacing),
      },
    })
  }, [book?.format, fontFamily, fontSize, lineSpacing, rendition, theme])

  const navigatePdf = (page: number) => {
    if (!pdfDocument) return
    const bounded = Math.min(Math.max(1, page), pdfDocument.numPages)
    saveProgress(String(bounded - 1), bounded, Math.round((bounded / pdfDocument.numPages) * 100))
  }

  const moveEpub = async (direction: 'next' | 'prev') => {
    try {
      await (direction === 'next' ? rendition?.next() : rendition?.prev())
    } catch (navigationError) {
      setError(navigationError instanceof Error ? navigationError.message : 'Could not change the reading position.')
    }
  }

  const addBookmark = async () => {
    if (!book) return
    try {
      const item = await apiRequest<ReaderBookmark>(`/api/digital-books/${encodeURIComponent(book.id)}/bookmarks`, {
        method: 'POST',
        body: JSON.stringify({ position, page_number: pageNumber, excerpt: selectedText }),
      })
      setBookmarks((current) => [item, ...current])
      setSelectedText('')
    } catch (bookmarkError) {
      setError(bookmarkError instanceof Error ? bookmarkError.message : 'Could not save this bookmark.')
    }
  }

  const translateSelection = async (task: 'translate' | 'explain') => {
    if (!selectedText.trim()) return
    setTranslating(true)
    setTranslation('')
    try {
      const response = await apiRequest<{ result: string }>('/api/ai/translate', {
        method: 'POST',
        body: JSON.stringify({ text: selectedText, target_language: targetLanguage, task }),
      })
      setTranslation(response.result)
    } catch (translationError) {
      setError(translationError instanceof Error ? translationError.message : 'Translation is unavailable.')
    } finally {
      setTranslating(false)
    }
  }

  const changeTheme = () => setTheme((current) => current === 'light' ? 'dark' : current === 'dark' ? 'sepia' : 'light')
  const toggleFullscreen = () => {
    if (document.fullscreenElement) void document.exitFullscreen()
    else void document.documentElement.requestFullscreen().catch((fullscreenError: unknown) => setError(fullscreenError instanceof Error ? fullscreenError.message : 'Full-screen mode is unavailable.'))
  }

  return (
    <section className={`${cardClass} ${colors.panel} space-y-4`}>
      <header className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex min-w-0 items-center gap-3">
          <Link to="/my-reading" aria-label="Back to My Reading" className={secondaryButtonClass}><ArrowLeft className="h-4 w-4" /></Link>
          <div className="min-w-0"><h2 className="truncate text-lg font-semibold">{book?.title ?? 'Ebook Reader'}</h2><p className={`truncate text-xs ${colors.muted}`}>{book?.author} · {book?.language} · {book?.format.toUpperCase()}</p></div>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <button type="button" onClick={changeTheme} className={secondaryButtonClass} aria-label={`Change reading theme; current theme is ${theme}`}>{theme === 'dark' ? <Moon className="h-4 w-4" /> : <Sun className="h-4 w-4" />}{theme}</button>
          <button type="button" onClick={toggleFullscreen} className={secondaryButtonClass}><Maximize className="h-4 w-4" /><span className="hidden sm:inline">Full screen</span></button>
        </div>
      </header>

      <div className="flex flex-wrap items-center gap-2 rounded-2xl border border-white/50 bg-black/[0.03] p-2">
        <button type="button" disabled={book?.format === 'pdf' ? pageNumber <= 1 : false} onClick={() => book?.format === 'pdf' ? navigatePdf(pageNumber - 1) : void moveEpub('prev')} aria-label="Previous page" className={secondaryButtonClass}><ArrowLeft className="h-4 w-4" /><span className="hidden sm:inline">Previous</span></button>
        {book?.format === 'pdf'
          ? <label className="flex items-center gap-2 text-xs">Page <input type="number" min={1} max={pageCount || 1} value={pageNumber} onChange={(event) => navigatePdf(Number(event.target.value) || 1)} className="w-16 rounded-lg border border-[#dfe8df] bg-white px-2 py-1 text-center text-sm text-[#20352B]" /> of {pageCount || '—'}</label>
          : <span className="px-2 text-xs">Section page {pageNumber || 1}</span>}
        <button type="button" disabled={book?.format === 'pdf' && pageNumber >= pageCount} onClick={() => book?.format === 'pdf' ? navigatePdf(pageNumber + 1) : void moveEpub('next')} aria-label="Next page" className={secondaryButtonClass}>Next<ArrowRight className="h-4 w-4" /></button>
        <div className="ml-auto flex flex-wrap items-center gap-2">
          <label className="flex items-center gap-1 text-xs" title="Text size"><button type="button" onClick={() => setFontSize((value) => Math.max(12, value - 1))} aria-label="Decrease font size" className="rounded-full p-1 hover:bg-white/60"><Minus className="h-3.5 w-3.5" /></button>{fontSize}<button type="button" onClick={() => setFontSize((value) => Math.min(36, value + 1))} aria-label="Increase font size" className="rounded-full p-1 hover:bg-white/60"><Plus className="h-3.5 w-3.5" /></button></label>
          <label className="sr-only" htmlFor="reader-font">Font family</label>
          <select id="reader-font" value={fontFamily} onChange={(event) => setFontFamily(event.target.value)} className="max-w-32 rounded-full border border-[#dfe8df] bg-white/80 px-3 py-2 text-xs text-[#20352B]">
            <option value="serif">Serif</option><option value="sans">Sans serif</option><option value="dyslexic">Arial</option>
          </select>
          <label className="flex items-center gap-1 text-xs">Spacing
            <select value={lineSpacing} onChange={(event) => setLineSpacing(Number(event.target.value))} className="rounded-full border border-[#dfe8df] bg-white/80 px-2 py-2 text-xs text-[#20352B]"><option value={1.4}>Compact</option><option value={1.7}>Comfortable</option><option value={2}>Relaxed</option></select>
          </label>
          {book?.format === 'epub' && contents.length > 0 && <button type="button" onClick={() => setShowToc((value) => !value)} className={secondaryButtonClass}><ChevronDown className={`h-4 w-4 transition ${showToc ? 'rotate-180' : ''}`} />Contents</button>}
          <button type="button" onClick={() => void addBookmark()} className={secondaryButtonClass}><Bookmark className="h-4 w-4" />Bookmark</button>
        </div>
      </div>

      <div className="h-2 overflow-hidden rounded-full bg-black/10" aria-label={`Reading progress ${Math.round(progressPercent)} percent`}><div className="h-full rounded-full bg-[#4b8c63] transition-all" style={{ width: `${Math.min(100, Math.max(0, progressPercent))}%` }} /></div>
      <p className={`text-right text-xs ${colors.muted}`}>{Math.round(progressPercent)}% complete</p>

      {error && <ErrorMessage>{error}</ErrorMessage>}
      {loading && <p role="status" className="py-12 text-center text-sm">Opening your book…</p>}
      {book && !error && (
        <div className={`${colors.canvas} min-h-[55vh] overflow-auto rounded-[22px] p-3 sm:p-6`}>
          {book.format === 'pdf'
            ? pdfDocument
              ? <PdfPage document={pdfDocument} pageNumber={pageNumber} scale={Math.min(1.35, Math.max(0.7, fontSize / 18))} fontFamily={fontFamily === 'sans' ? 'system-ui, sans-serif' : 'serif'} onError={setError} />
              : null
            : <div ref={epubHostRef} className={`mx-auto min-h-[55vh] w-full max-w-4xl overflow-hidden rounded-xl ${loading ? 'invisible' : ''}`} />}
        </div>
      )}
      {!loading && !error && book && (
        <>
          {showToc && <nav aria-label="Table of contents" className="max-h-48 overflow-auto rounded-2xl border border-white/60 bg-black/[0.03] p-3">{contents.map((item, index) => <button key={`${item.href}-${index}`} type="button" onClick={() => { void rendition?.display(item.href); setShowToc(false) }} className="block w-full rounded-lg px-3 py-2 text-left text-xs hover:bg-white/60">{item.label}</button>)}</nav>}
          <div className="flex items-center justify-between gap-2">
            <button type="button" disabled={book.format === 'pdf' && pageNumber <= 1} onClick={() => book.format === 'pdf' ? navigatePdf(pageNumber - 1) : void moveEpub('prev')} className={secondaryButtonClass}><ArrowLeft className="h-4 w-4" />Previous</button>
            <span className="text-xs">{book.format === 'pdf' ? `Page ${pageNumber} of ${pageCount || '—'}` : `${Math.round(progressPercent)}% read`}</span>
            <button type="button" disabled={book.format === 'pdf' && pageNumber >= pageCount} onClick={() => book.format === 'pdf' ? navigatePdf(pageNumber + 1) : void moveEpub('next')} className={secondaryButtonClass}>Next<ArrowRight className="h-4 w-4" /></button>
          </div>
        </>
      )}

      {selectedText && <section className="rounded-2xl border border-[#dbe8dd] bg-white/50 p-4">
        <div className="flex flex-wrap items-center justify-between gap-2"><h3 className="flex items-center gap-2 text-sm font-semibold"><Languages className="h-4 w-4 text-[#28634C]" />Selected passage</h3><button type="button" onClick={() => setSelectedText('')} className="text-xs text-[#718477]">Clear</button></div>
        <blockquote className="mt-2 max-h-32 overflow-auto whitespace-pre-wrap text-sm leading-6">{selectedText}</blockquote>
        <div className="mt-3 flex flex-wrap gap-2">
          <label className="sr-only" htmlFor="translation-target">Target language</label>
          <select id="translation-target" value={targetLanguage} onChange={(event) => setTargetLanguage(event.target.value)} className={fieldClass}>{languageOptions.map((language) => <option key={language} value={language}>{language}</option>)}</select>
          <button type="button" disabled={translating} onClick={() => void translateSelection('translate')} className={buttonClass}><Languages className="h-4 w-4" />{translating ? 'Working…' : 'Translate selection'}</button>
          <button type="button" disabled={translating} onClick={() => void translateSelection('explain')} className={secondaryButtonClass}>Explain selected text</button>
          <button type="button" onClick={() => void navigator.clipboard.writeText(selectedText).catch((copyError: unknown) => setError(copyError instanceof Error ? copyError.message : 'Copy is unavailable in this browser.'))} className={secondaryButtonClass}>Copy selection</button>
        </div>
        {translation && <div className="mt-3 grid gap-3 rounded-xl bg-white/60 p-3 md:grid-cols-2"><div><p className="text-[10px] font-semibold uppercase text-[#718477]">Original</p><p className="mt-1 whitespace-pre-wrap text-sm leading-6">{selectedText}</p></div><div><p className="text-[10px] font-semibold uppercase text-[#718477]">Translation / explanation</p><p className="mt-1 whitespace-pre-wrap text-sm leading-6">{translation}</p></div></div>}
        <p className="mt-2 text-[10px] text-[#89968b]">AI works only on the short text you select; full-book translation is not offered.</p>
      </section>}

      {bookmarks.length > 0 && <details className="rounded-2xl border border-white/60 bg-black/[0.02] p-3">
        <summary className="flex cursor-pointer list-none items-center gap-2 text-sm font-semibold"><BookMarked className="h-4 w-4 text-[#28634C]" />Bookmarks in this book ({bookmarks.length})</summary>
        <div className="mt-3 space-y-2">{bookmarks.map((bookmark) => <button key={bookmark.id} type="button" onClick={() => {
          if (book?.format === 'pdf') navigatePdf(bookmark.page_number)
          else void rendition?.display(bookmark.position)
        }} className="block w-full rounded-xl bg-white/55 px-3 py-2 text-left text-xs hover:bg-white"><span className="font-semibold">Page {bookmark.page_number}</span>{bookmark.excerpt && <span className="mt-1 block line-clamp-2 text-[#597162]">{bookmark.excerpt}</span>}</button>)}</div>
      </details>}
      <div className="flex items-center gap-2 text-[10px] text-[#89968b]"><Check className="h-3.5 w-3.5" />Reading position saves automatically to your account.</div>
    </section>
  )
}

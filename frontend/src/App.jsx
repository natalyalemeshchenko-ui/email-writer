import { useState } from "react"
import { createImage, readError, writeEmail } from "./api"

export default function App() {
  const [url, setUrl] = useState("")
  const [letter, setLetter] = useState(null)
  const [loading, setLoading] = useState(false)
  const [mode, setMode] = useState("")
  const [error, setError] = useState("")
  const [image, setImage] = useState(null)
  const [imageLoading, setImageLoading] = useState(false)
  const [imageError, setImageError] = useState("")

  const busy = loading || imageLoading
  const imageStale =
    image && letter && (image.subject !== letter.subject || image.body !== letter.body)

  async function compose(link, nextMode) {
    setLoading(true)
    setMode(nextMode)
    setError("")
    try {
      const data = await writeEmail(link)
      if (!data?.subject || !data?.body) {
        setError("В ответе сервера нет текста письма")
        return
      }
      setLetter({ url: link, subject: data.subject, body: data.body })
    } catch (requestError) {
      setError(readError(requestError))
    } finally {
      setLoading(false)
      setMode("")
    }
  }

  function onSubmit(event) {
    event.preventDefault()
    const link = url.trim()
    if (!link) {
      setError("Введите ссылку на статью")
      return
    }
    if (letter && link === letter.url) {
      compose(link, "regenerate")
      return
    }
    setLetter(null)
    setImage(null)
    setImageError("")
    compose(link, "create")
  }

  function onRegenerate() {
    if (!letter || busy) {
      return
    }
    compose(letter.url, "regenerate")
  }

  async function onCreateImage() {
    if (!letter || busy) {
      return
    }
    setImageLoading(true)
    setImageError("")
    try {
      const data = await createImage(letter.subject, letter.body)
      if (!data?.image) {
        setImageError("В ответе сервера нет картинки")
        return
      }
      setImage({ src: data.image, subject: letter.subject, body: letter.body })
    } catch (requestError) {
      setImageError(readError(requestError))
    } finally {
      setImageLoading(false)
    }
  }

  return (
    <main className="mx-auto w-full max-w-[760px] px-4 py-12 sm:py-16">
      <header>
        <p className="text-sm font-medium uppercase tracking-[0.16em] text-stone-500">
          Email-рассылка
        </p>
        <h1 className="mt-3 text-4xl font-semibold tracking-tight text-stone-900">
          Генератор текста для email-рассылки
        </h1>
        <p className="mt-4 max-w-xl text-base leading-7 text-stone-600">
          Вставьте ссылку на статью. Агент соберёт тему, текст и один призыв к действию.
        </p>
      </header>

      <form onSubmit={onSubmit} className="mt-8 flex flex-col gap-3 sm:flex-row">
        <label className="sr-only" htmlFor="article-url">
          Ссылка на статью
        </label>
        <input
          id="article-url"
          type="text"
          inputMode="url"
          autoComplete="url"
          placeholder="https://example.com/article"
          value={url}
          onChange={(event) => setUrl(event.target.value)}
          disabled={busy}
          className="min-w-0 flex-1 rounded-2xl border border-stone-200 bg-white px-4 py-3 text-base text-stone-900 outline-none ring-stone-400 placeholder:text-stone-400 focus:ring-2 disabled:opacity-60"
        />
        <button
          type="submit"
          disabled={busy}
          className="rounded-2xl bg-stone-900 px-5 py-3 text-base font-medium text-white transition hover:bg-stone-700 disabled:cursor-not-allowed disabled:opacity-60"
        >
          {mode === "create" ? "Составляем…" : "Составить письмо"}
        </button>
      </form>

      {error ? (
        <p className="mt-4 rounded-2xl bg-red-50 px-4 py-3 text-sm text-red-700 ring-1 ring-red-100" role="alert">
          {error}
        </p>
      ) : null}

      {mode === "create" && !letter ? (
        <p className="mt-6 text-sm text-stone-500">Читаем статью и собираем письмо…</p>
      ) : null}

      {letter ? (
        <article className="mt-8 overflow-hidden rounded-3xl border border-stone-200 bg-white shadow-sm">
          {image ? (
            <img src={image.src} alt="Иллюстрация к письму" className="h-52 w-full object-cover sm:h-64" />
          ) : imageLoading ? (
            <div className="flex h-52 items-center justify-center bg-stone-100 text-sm text-stone-500 sm:h-64">
              Рисуем иллюстрацию…
            </div>
          ) : null}
          {imageStale ? (
            <p className="px-6 pt-4 text-sm text-stone-500">
              Текст письма изменился. Иллюстрацию можно обновить.
            </p>
          ) : null}
          <div className="border-b border-stone-100 px-6 py-5">
            <p className="text-xs font-medium uppercase tracking-[0.14em] text-stone-400">Тема</p>
            <h2 className="mt-2 text-xl font-semibold tracking-tight text-stone-900">{letter.subject}</h2>
          </div>
          <div className="letter-body whitespace-pre-wrap px-6 py-5 text-base leading-7 text-stone-700">
            {letter.body}
          </div>
          {mode === "regenerate" ? (
            <p className="px-6 pb-2 text-sm text-stone-500">Собираем новый вариант…</p>
          ) : null}
          <div className="flex flex-col gap-3 px-6 pb-6 sm:flex-row">
            <button
              type="button"
              onClick={onRegenerate}
              disabled={busy}
              className="rounded-2xl bg-stone-900 px-5 py-3 text-sm font-medium text-white transition hover:bg-stone-700 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {mode === "regenerate" ? "Составляем…" : "Перегенерировать"}
            </button>
            <button
              type="button"
              onClick={onCreateImage}
              disabled={busy}
              className="rounded-2xl border border-stone-300 bg-white px-5 py-3 text-sm font-medium text-stone-800 transition hover:bg-stone-50 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {imageLoading ? "Рисуем…" : image ? "Перегенерировать картинку" : "Создать картинку"}
            </button>
          </div>
          {imageError ? (
            <p className="px-6 pb-6 text-sm text-red-700" role="alert">
              {imageError}
            </p>
          ) : null}
        </article>
      ) : null}
    </main>
  )
}

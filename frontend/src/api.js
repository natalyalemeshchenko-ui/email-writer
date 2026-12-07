import axios from "axios"

const client = axios.create({
  baseURL: "",
  timeout: 180000,
})

export async function writeEmail(url) {
  const { data } = await client.post("/email", { url })
  return data
}

export async function createImage(subject, body) {
  const { data } = await client.post("/image", { subject, body })
  return data
}

export function readError(error) {
  const detail = error?.response?.data?.detail
  if (typeof detail === "string" && detail.trim()) {
    return detail
  }
  if (Array.isArray(detail)) {
    const text = detail
      .map((item) => (typeof item === "string" ? item : item?.msg))
      .filter(Boolean)
      .join(" ")
    if (text) {
      return text
    }
  }
  if (error?.code === "ECONNABORTED") {
    return "Запрос занял слишком много времени. Попробуйте ещё раз."
  }
  if (!error?.response) {
    return "Не удалось связаться с сервером. Проверьте, что бэкенд запущен."
  }
  return "Не удалось выполнить запрос."
}

import axios from "axios";

const BASE = "http://127.0.0.1:8000/api/v1";
const OPEN = ["/auth/login/", "/auth/signup/", "/auth/refresh/"];

const api = axios.create({ baseURL: BASE });


api.interceptors.request.use((config) => {
  const token = localStorage.getItem("access");
  if (token && !OPEN.includes(config.url)) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});


api.interceptors.response.use(
  (res) => res,
  async (error) => {
    const original = error.config;
    const refresh = localStorage.getItem("refresh");
    if (
      error.response?.status === 401 &&
      refresh &&
      !original._retry &&
      !OPEN.includes(original.url)
    ) {
      original._retry = true;
      try {
        const { data } = await axios.post(`${BASE}/auth/refresh/`, { refresh });
        localStorage.setItem("access", data.access);
        original.headers.Authorization = `Bearer ${data.access}`;
        return api(original);
      } catch {
        localStorage.clear();
        window.location.reload();
      }
    }
    return Promise.reject(error);
  }
);

export default api;
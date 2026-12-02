import { createRoot } from "react-dom/client";
import {
  createBrowserRouter,
  RouterProvider,
  redirect,
} from "react-router-dom";
import {
  api,
  Shell,
  Home,
  Directory,
  Detail,
  Editor,
  Login,
  Failure,
  signIn,
  loadAvailability,
  CheckingWorkspace,
  manage,
  save,
} from "./workspace";
import { Organization, changeAccess } from "./Organization";
import { Queue, ExceptionDetail } from "./Exceptions";
import { PublicDemo } from "./PublicDemo";
import "./style.css";
const router = createBrowserRouter([
  { path: "/demo", Component: PublicDemo },
  {
    path: "/login",
    Component: Login,
    action: signIn,
    loader: loadAvailability,
    HydrateFallback: CheckingWorkspace,
  },
  {
    path: "/",
    Component: Shell,
    HydrateFallback: CheckingWorkspace,
    ErrorBoundary: Failure,
    loader: () => api("/account"),
    children: [
      {
        path: "exceptions",
        Component: Queue,
        loader: async ({ request }) => {
          const [data, members] = await Promise.all([
            api("/exceptions" + new URL(request.url).search),
            api("/exceptions/members"),
          ]);
          return { data, members };
        },
      },
      {
        path: "exceptions/:fid",
        Component: ExceptionDetail,
        loader: async ({ params, request }) => {
          const [d, members] = await Promise.all([
            api("/exceptions/" + params.fid + new URL(request.url).search),
            api("/exceptions/members"),
          ]);
          return { d, members };
        },
      },
      {
        path: "organization",
        Component: Organization,
        action: changeAccess,
        loader: ({ request }) =>
          api("/organization/members?" + new URL(request.url).searchParams),
      },
      { index: true, Component: Home, loader: () => api("/dashboard") },
      {
        path: "logout",
        action: async () => {
          await api("/logout", { method: "POST" });
          return redirect("/login");
        },
      },
      {
        path: "suppliers",
        Component: Directory,
        loader: async ({ request }) => {
          const params = new URL(request.url).searchParams;
          const q = params.get("q") || "",
            archived = params.get("archived") === "true" ? "true" : "false",
            page = Math.max(1, Number(params.get("page")) || 1);
          const verification = params.get("verification") || "all";
          const sort = params.get("sort") || "name";
          const data = await api(
            "/suppliers?" +
              new URLSearchParams({
                q,
                archived,
                verification,
                sort,
                paged: "true",
                page: String(page),
              }),
          );
          return {
            q,
            archived,
            page,
            sort,
            verification,
            rows: data.items,
            hasNext: data.has_next,
          };
        },
      },
      {
        path: "suppliers/new",
        Component: Editor,
        action: save,
        loader: () => null,
      },
      {
        path: "suppliers/:id/edit",
        Component: Editor,
        action: save,
        loader: ({ params }) => api("/suppliers/" + params.id),
      },
      {
        path: "suppliers/:id",
        Component: Detail,
        action: manage,
        loader: async ({ params, request }) => {
          const page = Math.max(
            1,
            Number(new URL(request.url).searchParams.get("documents")) || 1,
          );
          const base = "/suppliers/" + params.id;
          const [s, docs] = await Promise.all([
            api(base + "?workspace=true"),
            api(base + "/documents?paged=true&page=" + page),
          ]);
          return { s, docs: docs.items, page, hasNext: docs.has_next };
        },
      },
    ],
  },
]);
createRoot(document.getElementById("root")!).render(
  <RouterProvider router={router} />,
);

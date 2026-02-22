import { setRequestLocale } from "next-intl/server";
import ManagersClient from "./ManagersClient";

export default function ManagersPage({
    params: { locale },
}: {
    params: { locale: string };
}) {
    // Enable static rendering
    setRequestLocale(locale);

    return (
        <main className="min-h-screen p-4 w-full max-w-[1600px] mx-auto">
            <ManagersClient />
        </main>
    );
}

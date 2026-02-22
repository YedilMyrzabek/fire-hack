"use client"

import { useTranslations } from "next-intl";
import { ChartPieIcon } from "@/components/icons/lucide-animated/ChartPie";
import { FileStackIcon } from "@/components/icons/lucide-animated/FileStack";
import LangSwitcher from "./LangSwitcher";
import { NavigationMenu, NavigationMenuList } from "@/components/ui/navigation-menu";
import { NavigationMenuItemWithIcon } from "./NavigationMenuItemWithIcon";
import { ManagersIcon } from "../icons/lucide-animated/Managers";
import { AiAssistantIcon } from "../icons/lucide-animated/AiAssistant";
import { ThemeSwitcher } from "./ThemeSwitcher";
import { MapPinIcon } from "../icons/lucide-animated/MapPin";

export default function NavMenu() {
    const t = useTranslations("common.navMenu");

    return (
        <div
            className="fixed bottom-3 left-0 w-full flex justify-center z-50 pointer-events-none"
            style={{ paddingRight: "var(--removed-body-scroll-bar-size, 0px)" }}
        >
            <div className="pointer-events-auto">
                <NavigationMenu>
                    <NavigationMenuList>
                        <NavigationMenuItemWithIcon href="/dashboard" text={t("dashboard")} Icon={ChartPieIcon} />
                        <NavigationMenuItemWithIcon href="/tickets" text={t("tickets")} Icon={FileStackIcon} />
                        <NavigationMenuItemWithIcon href="/managers" text={t("managers")} Icon={ManagersIcon} />
                        <NavigationMenuItemWithIcon href="/ai-assistant" text={t("aiAssistant")} Icon={AiAssistantIcon} />
                        <NavigationMenuItemWithIcon href="/map" text={t("map")} Icon={MapPinIcon} />
                        <LangSwitcher />
                        {/* <ThemeSwitcher /> */}
                    </NavigationMenuList>
                </NavigationMenu>
            </div>
        </div>
    );
}
import { t } from "./i18n";

/** Assinatura no fim da tela. Só texto: sem animação, sem toque, sem foco.
 *  className="px-sign-fixed" nas páginas; "px-sign" no fim do menu rápido. */
export default function Signature({ className = "px-sign-fixed" }: { className?: string }) {
  return <div className={className}>{t("sign")}</div>;
}

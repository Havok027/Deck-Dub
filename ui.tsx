import { DialogButton } from "@decky/ui";
import { useEffect } from "react";
import type { CSSProperties, ReactNode } from "react";
import { setOverlayConfiguring } from "./api";
import { CSS_ALL } from "./styles";
import { BTN, BTN_ON } from "./theme";

interface BtnProps {
  children: ReactNode;
  onClick?: () => void;
  disabled?: boolean;
  on?: boolean;
  autoFocus?: boolean;
  style?: CSSProperties;
  label?: string;
  /** Texto longo: altura livre, alinhado à esquerda e com quebra de linha. */
  wide?: boolean;
  icon?: ReactNode;
}

/** Botão padrão (vidro + foco luminoso). Use no lugar do ButtonItem, que não recebe o estilo de foco. */
export function GButton({ children, onClick, disabled, on, autoFocus, style, label, wide, icon }: BtnProps) {
  return (
    <DialogButton
      className={`px-own px-glow${wide ? " px-opt" : ""}${on ? " px-on" : ""}`}
      {...(autoFocus ? ({ autoFocus: true } as any) : {})}
      disabled={disabled}
      aria-label={label}
      style={{ ...(on ? BTN_ON : BTN), opacity: disabled ? 0.5 : 1, ...style }}
      onClick={onClick}
    >
      {icon}
      {children}
    </DialogButton>
  );
}

/** Aplica o visual dentro de um modal (showModal). */
export function Skin({ children }: { children: ReactNode }) {
  return (
    <div className="px-glass-scope px-modal">
      <style>{CSS_ALL}</style>
      {children}
    </div>
  );
}

/** Telas de configuração (áreas/guia): pausa e limpa as boxes traduzidas enquanto a tela
 * estiver aberta, para elas não ficarem sobre a prévia; retoma ao sair. O backend conta
 * as telas abertas, então navegar do guia para o editor não retoma no meio do caminho. */
export function useConfiguringPause() {
  useEffect(() => {
    void setOverlayConfiguring(true).catch(() => undefined);
    return () => {
      void setOverlayConfiguring(false).catch(() => undefined);
    };
  }, []);
}

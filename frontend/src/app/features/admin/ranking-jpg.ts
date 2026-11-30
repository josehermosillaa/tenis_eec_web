import { Ranking } from '../../core/models';

export async function crearRankingJpg(liga: string, division: string, filas: Ranking[]): Promise<File> {
  const canvas = document.createElement('canvas');
  canvas.width = 1080;
  canvas.height = 1350;
  const ctx = canvas.getContext('2d');
  if (!ctx) throw new Error('No se pudo preparar el lienzo.');

  const fondo = ctx.createLinearGradient(0, 0, 1080, 1350);
  fondo.addColorStop(0, '#26282e');
  fondo.addColorStop(1, '#101114');
  ctx.fillStyle = fondo;
  ctx.fillRect(0, 0, 1080, 1350);
  const resplandor = ctx.createRadialGradient(980, 26, 0, 980, 26, 650);
  resplandor.addColorStop(0, 'rgba(191, 22, 48, .34)');
  resplandor.addColorStop(1, 'rgba(191, 22, 48, 0)');
  ctx.fillStyle = resplandor;
  ctx.fillRect(0, 0, 1080, 670);

  function redondear(x: number, y: number, ancho: number, alto: number, radio: number,
                      color: string, borde?: string): void {
    const c = ctx!;
    c.beginPath();
    c.roundRect(x, y, ancho, alto, radio);
    c.fillStyle = color;
    c.fill();
    if (borde) {
      c.lineWidth = 1.5;
      c.strokeStyle = borde;
      c.stroke();
    }
  }

  function escribir(valor: string | number, x: number, y: number, fuente: string,
                    color = '#ffffff', ancho = 970, alineacion: CanvasTextAlign = 'left'): void {
    const c = ctx!;
    c.font = fuente;
    c.fillStyle = color;
    c.textAlign = alineacion;
    c.fillText(String(valor), x, y, ancho);
  }

  redondear(54, 50, 166, 48, 24, '#48202a', '#72333e');
  escribir('TENIS EEC', 137, 81, 'bold 24px Arial', '#ff9298', 142, 'center');
  escribir(`TOP ${filas.length} DEL RANKING`, 54, 184, 'bold 75px Arial');
  escribir(liga, 54, 243, 'bold 36px Arial');
  escribir(division, 54, 288, '30px Arial', '#c6c8ce');

  const columnas = ['PJ', 'PG', 'PP', 'SETS', 'PTS'];
  const centros = [590, 683, 770, 871, 973];
  escribir('POS.', 93, 363, 'bold 22px Arial', '#c6c8ce', 70, 'center');
  escribir('JUGADOR', 147, 363, 'bold 22px Arial', '#c6c8ce');
  columnas.forEach((nombre, i) => escribir(nombre, centros[i], 363, 'bold 22px Arial', '#c6c8ce', 96, 'center'));

  filas.forEach((fila, i) => {
    const y = 385 + i * 106;
    const lider = fila.posicion === 1;
    redondear(54, y, 972, 94, 22, lider ? '#36242d' : '#25272e', lider ? '#8d404e' : '#363842');
    redondear(66, y + 20, 54, 54, 27, lider ? '#cc2434' : '#512630');
    redondear(930, y + 20, 86, 54, 27, lider ? '#7b293a' : '#38252e');
    escribir(fila.posicion, 93, y + 57, 'bold 30px Arial', '#fff', 52, 'center');
    escribir(fila.jugador, 147, y + 43, 'bold 32px Arial', '#fff', 388);
    escribir(fila.categoria, 147, y + 74, '24px Arial', '#c6c8ce', 388);
    const sets = `${fila.sets_ganados}/${fila.sets_perdidos}`;
    [fila.partidos, fila.ganados, fila.perdidos, sets, fila.puntos_totales].forEach((valor, j) =>
      escribir(valor, centros[j], y + 58, 'bold 30px Arial', j === 4 ? '#ff858c' : '#fff', 83, 'center')
    );
  });
  escribir('PJ · Jugados   PG · Ganados   PP · Perdidos   SETS · Ganados/perdidos   PTS · Puntos', 54, 1291, '22px Arial', '#c6c8ce');

  const blob = await new Promise<Blob>((resolve, reject) => {
    canvas.toBlob(resultado => {
      if (resultado?.type === 'image/jpeg') resolve(resultado);
      else reject(new Error('No se pudo generar el JPG.'));
    }, 'image/jpeg', 0.92);
  });
  return new File([blob], 'ranking-tenis-eec.jpg', {type: 'image/jpeg'});
}

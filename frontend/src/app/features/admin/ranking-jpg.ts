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
  ctx.fillStyle = '#f20d18';
  ctx.fillRect(0, 0, 1080, 14);

  function escribir(valor: string | number, x: number, y: number, fuente: string,
                    color = '#ffffff', ancho = 970, alineacion: CanvasTextAlign = 'left'): void {
    const c = ctx!;
    c.font = fuente;
    c.fillStyle = color;
    c.textAlign = alineacion;
    c.fillText(String(valor), x, y, ancho);
  }

  escribir('TENIS EEC', 54, 89, 'bold 28px Arial', '#ff666e');
  escribir(`TOP ${filas.length} DEL RANKING`, 54, 184, 'bold 75px Arial');
  escribir(liga, 54, 243, 'bold 36px Arial');
  escribir(division, 54, 288, '30px Arial', '#c6c8ce');

  const columnas = ['PJ', 'PG', 'PP', 'Dif. sets', 'Pts.'];
  const centros = [590, 683, 770, 871, 973];
  escribir('POS.', 54, 363, 'bold 22px Arial', '#c6c8ce');
  escribir('JUGADOR', 147, 363, 'bold 22px Arial', '#c6c8ce');
  columnas.forEach((nombre, i) => escribir(nombre, centros[i], 363, 'bold 22px Arial', '#c6c8ce', 96, 'center'));

  filas.forEach((fila, i) => {
    const y = 385 + i * 106;
    ctx.fillStyle = i % 2 ? '#27292e' : '#303238';
    ctx.fillRect(54, y, 972, 94);
    ctx.fillStyle = '#bd101a';
    ctx.fillRect(66, y + 19, 54, 56);
    escribir(fila.posicion, 93, y + 57, 'bold 30px Arial', '#fff', 52, 'center');
    escribir(fila.jugador, 147, y + 43, 'bold 32px Arial', '#fff', 388);
    escribir(fila.categoria, 147, y + 74, '24px Arial', '#c6c8ce', 388);
    const diferencia = fila.diferencia_sets > 0 ? `+${fila.diferencia_sets}` : fila.diferencia_sets;
    [fila.partidos, fila.ganados, fila.perdidos, diferencia, fila.puntos_totales].forEach((valor, j) =>
      escribir(valor, centros[j], y + 58, 'bold 30px Arial', j === 4 ? '#ff858c' : '#fff', 83, 'center')
    );
  });
  escribir('PJ  Jugados     PG  Ganados     PP  Perdidos     Pts.  Puntos totales', 54, 1291, '24px Arial', '#c6c8ce');

  const blob = await new Promise<Blob>((resolve, reject) => {
    canvas.toBlob(resultado => {
      if (resultado?.type === 'image/jpeg') resolve(resultado);
      else reject(new Error('No se pudo generar el JPG.'));
    }, 'image/jpeg', 0.92);
  });
  return new File([blob], 'ranking-tenis-eec.jpg', {type: 'image/jpeg'});
}

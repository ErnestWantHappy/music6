import { HtmlNode, HtmlNodeModel } from '@logicflow/core';

class zhangkongNode extends HtmlNode {
  setHtml(rootEl) {
    const { properties } = this.props.model;

    const el = document.createElement('div');
    el.className = 'uml-wrapper';
    // Placeholder SVG Icon
    const icon = `<svg t="1745843155923" class="icon" viewBox="0 0 1024 1024" version="1.1" xmlns="http://www.w3.org/2000/svg" p-id="5745" width="64" height="64"><path d="M763.319223 808.228571l74.24 182.052572c3.072 7.533714 2.194286 16.091429-2.194286 22.893714a24.064 24.064 0 0 1-20.114286 10.825143H208.823223a24.064 24.064 0 0 1-20.041143-10.825143 24.649143 24.649143 0 0 1-2.267429-22.820571l73.874286-182.345143A445.074286 445.074286 0 0 1 73.143223 444.123429C73.143223 198.802286 269.604937 0 512.000366 0s438.857143 198.802286 438.857143 444.123429c0 150.674286-74.166857 283.794286-187.538286 364.105142z m-63.049143 37.229715A432.859429 432.859429 0 0 1 512.000366 888.173714c-67.437714 0-131.364571-15.36-188.489143-42.934857L280.722651 950.857143h462.482286l-42.934857-105.325714z m178.249143-401.334857C878.519223 239.177143 714.386651 73.142857 512.000366 73.142857S145.554651 239.250286 145.554651 444.050286c0 204.873143 164.059429 370.907429 366.445715 370.907428s366.445714-166.034286 366.445714-370.834285h0.073143z m-201.362286 0a167.497143 167.497143 0 0 0-81.92-146.432 163.474286 163.474286 0 0 0-166.4 0 167.497143 167.497143 0 0 0-81.92 146.432C347.867794 535.625143 421.449509 609.206857 512.000366 609.206857s164.059429-73.581714 165.156571-165.083428z m72.411429 0c0 132.681143-106.349714 240.347429-237.568 240.347428-131.145143 0-237.494857-107.666286-237.494857-240.347428 0-132.754286 106.349714-240.347429 237.494857-240.347429 131.218286 0 237.568 107.593143 237.568 240.347429z m-173.056 0A64.877714 64.877714 0 0 0 512.000366 378.88c-35.547429 0-64.438857 29.257143-64.438857 65.243429 0 36.059429 28.891429 65.243429 64.438857 65.243428 35.620571 0 64.512-29.257143 64.512-65.243428z m72.411428 0A137.654857 137.654857 0 0 1 512.000366 582.582857a137.654857 137.654857 0 0 1-136.777143-138.459428c0-76.507429 61.220571-138.459429 136.777143-138.459429 75.629714 0 136.923429 61.952 136.923428 138.459429z" fill="#1296db" p-id="5746"></path></svg>`
    const html = `
      <div>
        <div class="uml-headExport">
                    ${icon}
                    <div>识别设备</div>
        </div>
      </div>
    `;
    el.innerHTML = html;
    rootEl.innerHTML = '';
    rootEl.appendChild(el);
    // @ts-ignore
    window.stop = (ev) => {
      ev.stopPropagation();
    };
    // @ts-ignore
    window.setData = () => {
      const { graphModel, model } = this.props;
      graphModel.eventCenter.emit('custom:zhangkong-click', model);
    };
  }
}

class zhangkongNodeModel extends HtmlNodeModel {
  getNodeStyle() {
    const style = super.getNodeStyle();
    style.strokeWidth = 0.1;
    return style;
  }
  initNodeData(data) {
    super.initNodeData(data);
    this.text.editable = false;
    this.width = 120;
    this.height = 100;
    // No connection rules by default
    this.sourceRules = [];
    this.targetRules = [];
  }
  setAttributes() {
    let that = this;
  }
}

export default {
  type: 'zhangkong-node',
  view: zhangkongNode,
  model: zhangkongNodeModel,
};
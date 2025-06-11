import { HtmlNode, HtmlNodeModel } from '@logicflow/core';

class responseNode extends HtmlNode {
  setHtml(rootEl) {
    const { properties } = this.props.model;

    const el = document.createElement('div');
    el.className = 'uml-wrapper';
    // Placeholder SVG Icon
    const icon = `<svg t="1745501650819" class="icon" viewBox="0 0 1024 1024" version="1.1" xmlns="http://www.w3.org/2000/svg" p-id="6713" width="64" height="64"><path d="M941.533 652.836L700.72 387.696H322.29L81.474 652.836h260.998c-1.308 37.768 2.028 81.335 25.401 114.58 12.688 18.048 29.91 31.791 52.649 42.017 22.935 10.314 50.936 16.762 85.603 19.711l0.938 0.079 0.939-0.038c58.336-2.355 99.717-17.659 126.507-46.782 26.259-28.547 38.002-68.921 37.397-129.566h269.627zM612.432 762.091c-20.985 22.813-55.241 34.946-104.7 37.079-57.971-5.07-95.697-21.104-115.315-49.008-15.203-21.622-21.479-52.004-19.899-97.326h269.396c0.589 52.586-8.681 86.643-29.482 109.255zM700.721 253.627H528.708V48.512h-51.713v205.115H322.291v102.688h378.43z" fill="#1296db" p-id="6714"></path><path d="M513.616 882.902c-7.196 0-13.031 5.793-13.031 12.944v64.707c0 7.153 5.835 12.945 13.031 12.945 7.194 0 13.02-5.792 13.02-12.945v-64.707c0-7.151-5.823-12.944-13.02-12.944z m-120.332-19.715c-6.212-3.604-14.189-1.52-17.813 4.655l-32.82 55.896c-3.631 6.176-1.525 14.104 4.687 17.707s14.189 1.521 17.819-4.655l32.815-55.906c3.629-6.165 1.53-14.094-4.688-17.697z m-105.488-78.843l-56.427 32.321c-6.233 3.571-8.37 11.489-4.777 17.687 3.598 6.187 11.564 8.313 17.792 4.74l56.434-32.332c6.228-3.57 8.37-11.479 4.771-17.676-3.593-6.186-11.56-8.312-17.793-4.74z m506.34 32.874l-53.632-35.925c-5.931-3.964-13.498-1.604-16.91 5.283-3.422 6.876-1.382 15.666 4.538 19.642l53.632 35.913c5.922 3.977 13.499 1.605 16.91-5.271 3.423-6.878 1.382-15.677-4.538-19.642zM652.329 863.08c-3.221-5.867-10.311-7.854-15.836-4.432-5.527 3.422-7.388 10.958-4.167 16.823l29.176 53.133c3.221 5.867 10.311 7.854 15.836 4.433 5.527-3.422 7.388-10.958 4.167-16.824l-29.176-53.133z" fill="#1296db" p-id="6715"></path></svg>`
    const html = `
      <div>
        <div class="uml-headExport">
                    ${icon}
                    <div>开关灯</div>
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
      graphModel.eventCenter.emit('custom:response-click', model);
    };
  }
}

class responseNodeModel extends HtmlNodeModel {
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
  type: 'response-node',
  view: responseNode,
  model: responseNodeModel,
};
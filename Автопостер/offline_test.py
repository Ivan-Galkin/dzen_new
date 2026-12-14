from PIL import Image
import poster as p
from unittest.mock import Mock
from tempfile import TemporaryDirectory

def test():
    with TemporaryDirectory() as tmp:
        p.ROOT = p.Path(tmp)
        stories = p.ROOT / 'Рассказы'
        stories.mkdir()
        links = []
        for n, title in enumerate(sorted(p.TEST)):
            opening = 'Начало рассказа номер ' + str(n) + ' про жизнь в маленьком далёком городе. '
            (stories / f'Рассказ-{n}.md').write_text(title+'\n\n'+opening*150,encoding='utf8')
            anchor = Mock()
            anchor.evaluate.side_effect = [f'https://dzen.ru/a/test{n}', [f'{title}\n{opening}\nОжидает публикации\n14 дек 0{n+7}:00',f'https://example.org/{n}']]
            links.append(anchor)
        wrapper = Mock()
        page = wrapper.new_page.return_value
        page.url = p.CHANNEL['pending']
        page.inner_text.return_value = 'Ожидают публикации 2'
        page.locator.return_value.all.return_value = links
        def get(src, **kw):
            buf = p.io.BytesIO()
            Image.new('RGB',(100+int(src[-1]),100)).save(buf,'PNG')
            response = Mock(ok=True)
            response.body.return_value = buf.getvalue()
            return response
        wrapper.request.get = get
        jobs=p.collect(wrapper,True)
        assert p.scheduled("14 дек 07:00", p.datetime.now(p.MSK)).hour == 7
        sent=[]
        def send(text,image):
            n=int(text[-1])
            assert text.startswith(sorted(p.TEST)[n])
            assert 'номер '+str(n) in text and Image.open(p.io.BytesIO(image['buffer'])).width==100+n
            assert len(text) in (4000,1024)
            sent.append(text)
            return len(sent)
        db=p.sqlite3.connect(':memory:')
        for _ in range(2):
            p.deliver(db,jobs,dict(max=send,telegram=send),True)
        assert len(set(sent))==len(sent)==4


if __name__=='__main__':
    test()
